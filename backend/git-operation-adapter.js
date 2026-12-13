'use strict';

const fs = require('node:fs');
const pathModule = require('node:path');
const { execFile } = require('node:child_process');
const { promisify } = require('node:util');
const { canonicalHash } = require('./evidence/ledger');

const execFileAsync = promisify(execFile);
const TASK_DIGEST_PREFIX = 'blake3-512:';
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

class GitSovereignOperationAdapter {
  constructor({ repositories, verifyGateReceipt, verifyMachineKey, scar }) {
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
        !receipt.event_hash.startsWith(TASK_DIGEST_PREFIX) ||
        !isLowerHex(receipt.event_hash.slice(TASK_DIGEST_PREFIX.length), TASK_DIGEST_HEX_LENGTH) ||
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
    const validBlake3Prefixed = taskDigest.startsWith(TASK_DIGEST_PREFIX) &&
      isLowerHex(taskDigest.slice(TASK_DIGEST_PREFIX.length), TASK_DIGEST_HEX_LENGTH);
    const validGenesisBlake3 = isLowerHex(taskDigest, TASK_DIGEST_HEX_LENGTH);
    const validGenesisSha256 = isLowerHex(taskDigest, 64);
    if (!validBlake3Prefixed && !validGenesisBlake3 && !validGenesisSha256) {
      throw new GitSovereignOperationDenied('TASK_DIGEST_INVALID');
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

    const claims = await this.verifyGateReceipt(authorizationReceipt, {
      task_id: taskId,
      task_digest: taskDigest,
      repo_id: repoId,
      capability: 'git.read.' + operation,
    });
    if (!claims || claims.signature_verified !== true ||
        claims.issuer !== 'gateone' || claims.decision !== 'ALLOW' ||
        claims.task_id !== taskId ||
        claims.task_digest !== taskDigest ||
        claims.repo_id !== repoId ||
        claims.capability !== 'git.read.' + operation ||
        typeof claims.authorization_id !== 'string' ||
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
