'use strict';

const fs = require('node:fs');
const path = require('node:path');
const { spawn } = require('node:child_process');

const MAX_INPUT_BYTES = 131072;
const MAX_OUTPUT_BYTES = 16384;

function verifierError(code, message) {
  const error = new Error(message);
  error.code = code;
  return error;
}

function createGateOneReceiptVerifier(options = {}) {
  const python = options.python || process.env.GATEONE_PYTHON || 'python3';
  const rootValue = options.repoRoot || process.env.GATEONE_REPO_ROOT;
  const scriptValue = options.scriptPath || process.env.GATEONE_RECEIPT_VERIFIER_PATH;
  const timeoutMs = Number.isSafeInteger(options.timeoutMs) && options.timeoutMs > 0
    ? Math.min(options.timeoutMs, 30000)
    : 5000;

  return async function verifyGateOneReceipt(receipt, binding) {
    if (!rootValue) {
      throw verifierError('GATEONE_VERIFIER_NOT_CONFIGURED', 'GATEONE_REPO_ROOT is not configured');
    }
    for (const key of ['GATEONE_MLDSA87_PUBLIC_KEY_B64', 'GATEONE_TRUST_DB_PATH', 'OQS_INSTALL_PATH']) {
      if (!process.env[key]) {
        throw verifierError('GATEONE_VERIFIER_NOT_CONFIGURED', 'GateOne trust configuration is incomplete');
      }
    }

    let root;
    let script;
    try {
      root = fs.realpathSync(path.resolve(rootValue));
      const candidate = scriptValue
        ? (path.isAbsolute(scriptValue) ? scriptValue : path.resolve(root, scriptValue))
        : path.join(root, 'scripts', 'verify_authorization_receipt.py');
      const stat = fs.lstatSync(candidate);
      if (!stat.isFile() || stat.isSymbolicLink()) throw new Error('not a regular file');
      script = fs.realpathSync(candidate);
      const relative = path.relative(root, script);
      if (!relative || relative.startsWith('..') || path.isAbsolute(relative)) {
        throw new Error('verifier escaped GateOne repository');
      }
    } catch {
      throw verifierError('GATEONE_VERIFIER_NOT_CONFIGURED', 'GateOne verifier script is unavailable');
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
    try {
      input = Buffer.from(JSON.stringify(request), 'utf8');
    } catch {
      throw verifierError('GATEONE_INPUT_INVALID', 'GateOne verification input is not serializable');
    }
    if (input.length > MAX_INPUT_BYTES) {
      throw verifierError('GATEONE_INPUT_TOO_LARGE', 'GateOne verification input exceeds the size limit');
    }

    const env = { ...process.env };
    delete env.PYTHONPATH;
    env.PYTHONPATH = [path.join(root, 'src'), root].join(path.delimiter);

    return new Promise((resolve, reject) => {
      let settled = false;
      let stdout = Buffer.alloc(0);
      let stderrSize = 0;
      const child = spawn(python, [script], {
        cwd: root,
        env,
        shell: false,
        windowsHide: true,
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
        finish(verifierError('GATEONE_VERIFIER_TIMEOUT', 'GateOne receipt verification timed out'));
      }, timeoutMs);
      if (typeof timer.unref === 'function') timer.unref();

      child.stdout.on('data', (chunk) => {
        stdout = Buffer.concat([stdout, chunk]);
        if (stdout.length > MAX_OUTPUT_BYTES) {
          child.kill();
          finish(verifierError('GATEONE_VERIFIER_OUTPUT_INVALID', 'GateOne verifier output exceeded the size limit'));
        }
      });
      child.stderr.on('data', (chunk) => {
        stderrSize += chunk.length;
        if (stderrSize > MAX_OUTPUT_BYTES) {
          child.kill();
          finish(verifierError('GATEONE_VERIFIER_OUTPUT_INVALID', 'GateOne verifier diagnostics exceeded the size limit'));
        }
      });
      child.on('error', () => {
        finish(verifierError('GATEONE_VERIFIER_UNAVAILABLE', 'Unable to start GateOne verifier'));
      });
      child.on('close', (code) => {
        if (settled) return;
        let result;
        try {
          result = JSON.parse(stdout.toString('utf8'));
        } catch {
          finish(verifierError('GATEONE_VERIFIER_OUTPUT_INVALID', 'GateOne verifier returned invalid JSON'));
          return;
        }
        if (code !== 0 || !result || result.ok !== true || !result.claims || typeof result.claims !== 'object') {
          const reason = typeof result?.reason_code === 'string' ? result.reason_code : 'GATEONE_RECEIPT_INVALID';
          finish(verifierError(reason, 'GateOne rejected the authorization receipt'));
          return;
        }
        finish(null, result.claims);
      });
      child.stdin.on('error', () => {});
      child.stdin.end(input);
    });
  };
}

module.exports = { createGateOneReceiptVerifier };
