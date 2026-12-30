'use strict';

const fs = require('node:fs');
const pathModule = require('node:path');
const { execFile, spawn } = require('node:child_process');
const { promisify } = require('node:util');
const { canonicalHash } = require('./evidence/ledger');

const execFileAsync = promisify(execFile);
const SCAR_HASH_PREFIX = 'blake3-512:';
const TASK_DIGEST_HEX_LENGTH = 128;
const READ_OPERATIONS = new Set(['status', 'log', 'branch_list']);

function isLowerHex(value, expectedLength) {
  if (typeof value !== 'string' || value.length !== expectedLength) return false;
  for (let index = 0; index < value.length; index += 1) {
    const code = value.charCodeAt(index);
    if (!((code >= 48 && code <= 57) || (code >= 97 && code <= 102))) return false;
  }
  return true;
}

function requireText(value, field) {
  if (typeof value !== 'string' || value.length === 0 || value.trim() !== value) {
    throw new TypeError(field + ' must be a non-empty canonical string');
  }
  return value;
}

class GitSovereignOperationDenied extends Error {
  constructor(code) {
    super(code);
    this.name = 'GitSovereignOperationDenied';
    this.code = code;
  }
}

function createGateOneReceiptVerifier(options = {}) {
  const python = options.python || process.env.GATEONE_PYTHON || 'python3';
  const rootValue = options.repoRoot || process.env.GATEONE_REPO_ROOT;
  const scriptValue = options.scriptPath || process.env.GATEONE_RECEIPT_VERIFIER_PATH;
  const timeoutMs = Number.isSafeInteger(options.timeoutMs) && options.timeoutMs > 0
    ? Math.min(options.timeoutMs, 30000)
    : 5000;

  return async function verifyGateOneReceipt(receipt, binding) {
    if (!rootValue) throw new GitSovereignOperationDenied('GATEONE_VERIFIER_NOT_CONFIGURED');
    for (const key of ['GATEONE_MLDSA87_PUBLIC_KEY_B64', 'GATEONE_TRUST_DB_PATH', 'OQS_INSTALL_PATH']) {
      if (!process.env[key]) throw new GitSovereignOperationDenied('GATEONE_VERIFIER_NOT_CONFIGURED');
    }
    let root;
    let script;
    try {
      root = fs.realpathSync(pathModule.resolve(rootValue));
      const candidate = scriptValue
        ? (pathModule.isAbsolute(scriptValue) ? scriptValue : pathModule.resolve(root, scriptValue))
        : pathModule.join(root, 'scripts', 'verify_authorization_receipt.py');
      const stat = fs.lstatSync(candidate);
      if (!stat.isFile() || stat.isSymbolicLink()) throw new Error('not a regular file');
      script = fs.realpathSync(candidate);
      const relative = pathModule.relative(root, script);
      if (!relative || relative.startsWith('..') || pathModule.isAbsolute(relative)) throw new Error('path escaped repository');
    } catch {
      throw new GitSovereignOperationDenied('GATEONE_VERIFIER_NOT_CONFIGURED');
    }
    const request = {
      receipt,
      task_envelope: binding.task_envelope,
      task_payload: binding.task_payload,
      expected_task_id: binding.expected_task_id,
      expected_task_digest: binding.expected_task_digest,
      expected_capability_id: binding.expected_capability_id,
      expected_audience: binding.expected_audience,
    };
    let input;
    try { input = Buffer.from(JSON.stringify(request), 'utf8'); } catch {
      throw new GitSovereignOperationDenied('GATEONE_INPUT_INVALID');
    }
    if (input.length > 131072) throw new GitSovereignOperationDenied('GATEONE_INPUT_TOO_LARGE');
    const env = { ...process.env };
    delete env.PYTHONPATH;
    env.PYTHONPATH = [pathModule.join(root, 'src'), root].join(pathModule.delimiter);

    return new Promise((resolve, reject) => {
      let settled = false;
      let stdout = Buffer.alloc(0);
      let stderrSize = 0;
      const child = spawn(python, [script], {
        cwd: root, env, shell: false, windowsHide: true,
        stdio: ['pipe', 'pipe', 'pipe'],
      });
      const finish = (error, value) => {
        if (settled) return;
        settled = true;
        clearTimeout(timer);
        if (error) reject(error);
        else resolve(value);
      };
      const timer = setTimeout(() => {
        child.kill();
        finish(new GitSovereignOperationDenied('GATEONE_VERIFIER_TIMEOUT'));
      }, timeoutMs);
      if (typeof timer.unref === 'function') timer.unref();
      child.stdout.on('data', (chunk) => {
        stdout = Buffer.concat([stdout, chunk]);
        if (stdout.length > 16384) {
          child.kill();
          finish(new GitSovereignOperationDenied('GATEONE_VERIFIER_OUTPUT_INVALID'));
        }
      });
      child.stderr.on('data', (chunk) => {
        stderrSize += chunk.length;
        if (stderrSize > 16384) {
          child.kill();
          finish(new GitSovereignOperationDenied('GATEONE_VERIFIER_OUTPUT_INVALID'));
        }
      });
      child.on('error', () => finish(new GitSovereignOperationDenied('GATEONE_VERIFIER_UNAVAILABLE')));
      child.on('close', (code) => {
        if (settled) return;
        let result;
        try { result = JSON.parse(stdout.toString('utf8')); } catch {
          finish(new GitSovereignOperationDenied('GATEONE_VERIFIER_OUTPUT_INVALID'));
          return;
        }
        if (code !== 0 || result?.ok !== true || !result.claims || typeof result.claims !== 'object') {
          finish(new GitSovereignOperationDenied(
            typeof result?.reason_code === 'string' ? result.reason_code : 'GATEONE_RECEIPT_INVALID',
          ));
          return;
        }
        finish(null, result.claims);
      });
      child.stdin.on('error', () => {});
      child.stdin.end(input);
    });
  };
}

function normalizeJson(value) {
  if (Array.isArray(value)) return value.map(normalizeJson);
  if (value && typeof value === 'object') {
    return Object.fromEntries(Object.keys(value).sort().map((key) => [key, normalizeJson(value[key])]));
  }
  return value;
}

function sameJson(left, right) {
  return JSON.stringify(normalizeJson(left)) === JSON.stringify(normalizeJson(right));
}

class GitSovereignOperationAdapter {
  constructor({ repositories, verifyGateReceipt = createGateOneReceiptVerifier(), verifyMachineKey, scar }) {
    if (!repositories || typeof repositories !== 'object' || Array.isArray(repositories)) {
      throw new TypeError('repository allowlist is required');
    }
    if (typeof verifyGateReceipt !== 'function') {
      throw new TypeError('cryptographic GateOne receipt verifier is required');
    }
    if (typeof verifyMachineKey !== 'function') {
      throw new TypeError('verified machine-key metadata provider is required');
    }
    if (!scar || scar.durable !== true ||
        typeof scar.record !== 'function' ||
        typeof scar.verifyChain !== 'function') {
      throw new TypeError('durable signed SCAR recorder is required');
    }
    this.repositories = new Map();
    for (const [repoId, repoPath] of Object.entries(repositories)) {
      requireText(repoId, 'repo_id');
      if (typeof repoPath !== 'string' || !pathModule.isAbsolute(repoPath)) {
        throw new TypeError('repository paths must be absolute');
      }
      const resolved = fs.realpathSync(repoPath);
      if (!fs.statSync(resolved).isDirectory()) throw new TypeError('repository path must be a directory');
      this.repositories.set(repoId, resolved);
    }
    this.verifyGateReceipt = verifyGateReceipt;
    this.verifyMachineKey = verifyMachineKey;
    this.scar = scar;
  }

  async _record(kind, actor, payload) {
    const receipt = await this.scar.record({
      kind,
      actor,
      event_class: kind.endsWith('_FAILED') ? 'security' : 'routing',
      payload,
    });
    if (!receipt || typeof receipt.event_hash !== 'string' ||
        !receipt.event_hash.startsWith(SCAR_HASH_PREFIX) ||
        !isLowerHex(receipt.event_hash.slice(SCAR_HASH_PREFIX.length), TASK_DIGEST_HEX_LENGTH) ||
        typeof receipt.signature !== 'string' || receipt.signature.length === 0) {
      throw new GitSovereignOperationDenied('SCAR_SIGNED_RECEIPT_MISSING');
    }
    if (await this.scar.verifyChain() !== true) {
      throw new GitSovereignOperationDenied('SCAR_CHAIN_VERIFICATION_FAILED');
    }
    return receipt;
  }

  async _runGit(repositoryPath, args) {
    const { stdout, stderr } = await execFileAsync('git', args, {
      cwd: repositoryPath,
      encoding: 'utf8',
      timeout: 10000,
      maxBuffer: 1024 * 1024,
      windowsHide: true,
    });
    return { stdout, stderr };
  }

  async execute({ task, authorizationReceipt, repoId, operation, args = {} }) {
    if (!task || typeof task !== 'object' || Array.isArray(task)) {
      throw new GitSovereignOperationDenied('TASK_ENVELOPE_REQUIRED');
    }
    const taskId = requireText(task.task_id, 'task_id');
    const taskDigest = requireText(task.task_digest, 'task_digest');
    if (!isLowerHex(taskDigest, TASK_DIGEST_HEX_LENGTH)) {
      throw new GitSovereignOperationDenied('TASK_DIGEST_INVALID');
    }
    const taskEnvelope = task.task_envelope;
    const taskPayload = task.task_payload;
    if (!taskEnvelope || typeof taskEnvelope !== 'object' || Array.isArray(taskEnvelope) ||
        !taskPayload || typeof taskPayload !== 'object' || Array.isArray(taskPayload)) {
      throw new GitSovereignOperationDenied('GENESIS_V3_ENVELOPE_AND_PAYLOAD_REQUIRED');
    }
    requireText(repoId, 'repo_id');
    if (!READ_OPERATIONS.has(operation)) {
      throw new GitSovereignOperationDenied('OPERATION_NOT_ALLOWLISTED');
    }
    const allowedArgKeys = operation === 'log' ? new Set(['limit']) : new Set();
    if (!args || typeof args !== 'object' || Array.isArray(args) ||
        Object.keys(args).some((key) => !allowedArgKeys.has(key))) {
      throw new GitSovereignOperationDenied('OPERATION_ARGUMENTS_INVALID');
    }
    const repositoryPath = this.repositories.get(repoId);
    if (!repositoryPath) throw new GitSovereignOperationDenied('REPOSITORY_NOT_ALLOWLISTED');

    const capability = 'git.read.' + operation;
    const intent = capability;
    const scope = 'repository/read';
    if (taskEnvelope.schema_version !== 'sovereignty.genesis.task-envelope.v3' ||
        taskEnvelope.hash_algorithm !== 'BLAKE3-512' ||
        taskEnvelope.signature_algorithm !== 'ML-DSA-87' ||
        taskEnvelope.envelope_id !== taskId ||
        taskEnvelope.digest !== taskDigest ||
        taskEnvelope.target !== repoId ||
        taskEnvelope.intent !== intent ||
        typeof taskEnvelope.actor !== 'string' || !taskEnvelope.actor.trim() ||
        !Array.isArray(taskEnvelope.constraints?.scope) ||
        !taskEnvelope.constraints.scope.includes(scope) ||
        taskPayload.operation !== intent ||
        taskPayload.target !== repoId ||
        taskPayload.capability_id !== capability ||
        taskPayload.scope !== scope ||
        !sameJson(taskPayload.input, args)) {
      throw new GitSovereignOperationDenied('GENESIS_TASK_BINDING_INVALID');
    }

    const claims = await this.verifyGateReceipt(authorizationReceipt, {
      task_envelope: taskEnvelope,
      task_payload: taskPayload,
      expected_task_id: taskId,
      expected_task_digest: taskDigest,
      expected_capability_id: capability,
      expected_audience: 'git-sovereign',
    });
    const expectedScopes = taskEnvelope.constraints.scope;
    if (!claims || claims.signature_verified !== true ||
        claims.hash_algorithm !== 'BLAKE3-512' ||
        claims.signature_algorithm !== 'ML-DSA-87' ||
        claims.issuer !== 'gateone' || claims.decision !== 'ALLOW' ||
        claims.task_id !== taskId ||
        claims.task_digest !== taskDigest ||
        claims.capability !== capability ||
        claims.identity_id !== taskEnvelope.actor ||
        !Array.isArray(claims.scopes) ||
        JSON.stringify([...claims.scopes].sort()) !== JSON.stringify([...expectedScopes].sort()) ||
        typeof claims.authorization_id !== 'string' || !claims.authorization_id ||
        typeof claims.expires_at_utc !== 'string') {
      throw new GitSovereignOperationDenied('GATEONE_RECEIPT_BINDING_INVALID');
    }
    const expiry = Date.parse(claims.expires_at_utc);
    if (!Number.isFinite(expiry) || expiry <= Date.now()) {
      throw new GitSovereignOperationDenied('GATEONE_RECEIPT_EXPIRED');
    }

    const key = await this.verifyMachineKey();
    if (!key || key.verified !== true || key.key_class !== 'machine' ||
        typeof key.key_id !== 'string' || !key.key_id) {
      throw new GitSovereignOperationDenied('MACHINE_SIGNING_KEY_NOT_VERIFIED');
    }

    const requestEvidence = {
      task_id: taskId,
      task_digest: taskDigest,
      repo_id: repoId,
      operation,
      authorization_id: claims.authorization_id,
      machine_key_id: key.key_id,
      phase: 'before',
    };
    await this._record('GIT_OPERATION_REQUESTED', 'gitsov-machine-adapter', requestEvidence);

    try {
      const top = await this._runGit(repositoryPath, ['rev-parse', '--show-toplevel']);
      if (pathModule.resolve(top.stdout.trim()) !== repositoryPath) {
        throw new GitSovereignOperationDenied('REPOSITORY_ROOT_MISMATCH');
      }

      let command;
      if (operation === 'status') {
        command = ['status', '--short', '--branch'];
      } else if (operation === 'log') {
        const limit = args.limit === undefined ? 10 : args.limit;
        if (!Number.isInteger(limit) || limit < 1 || limit > 50) {
          throw new GitSovereignOperationDenied('LOG_LIMIT_INVALID');
        }
        command = ['log', '-n', String(limit), '--oneline', '--decorate'];
      } else {
        command = ['branch', '--list', '--format=%(refname:short)'];
      }

      const result = await this._runGit(repositoryPath, command);
      const outputDigest = canonicalHash({ stdout: result.stdout, stderr: result.stderr });
      const resultEvidence = {
        ...requestEvidence,
        phase: 'after',
        result: 'PASS',
        output_digest: outputDigest,
      };
      const scarReceipt = await this._record('GIT_OPERATION_COMPLETED', 'gitsov-machine-adapter', resultEvidence);
      return {
        status: 'PASS',
        task_id: taskId,
        task_digest: taskDigest,
        repo_id: repoId,
        operation,
        output: result.stdout,
        output_digest: outputDigest,
        scar_event_hash: scarReceipt.event_hash,
      };
    } catch (error) {
      const failureEvidence = {
        ...requestEvidence,
        phase: 'after',
        result: 'FAIL',
        error_code: error.code || error.name || 'GIT_OPERATION_FAILED',
      };
      await this._record('GIT_OPERATION_FAILED', 'gitsov-machine-adapter', failureEvidence);
      throw error;
    }
  }
}

module.exports = { GitSovereignOperationAdapter, GitSovereignOperationDenied };
