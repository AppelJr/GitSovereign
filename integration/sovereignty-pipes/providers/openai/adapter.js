'use strict';

/**
 * OpenAI Provider Lane v1.0.0
 *
 * Provider adapter only. It formats and validates OpenAI Responses API
 * requests/responses. It does not grant authority, select policy, execute
 * tools, or perform automatic fallback.
 *
 * Live transport is deliberately not enabled in this module. A future
 * transport must be separately authorized, use a lane-local secret resolver,
 * enforce egress policy, and write durable SCAR evidence before release.
 */

const { randomUUID } = require('node:crypto');

const PARTICIPANT_ID = 'openai-api';
const PROVIDER_ID = 'openai';
const CONNECTOR_ID = 'openai-responses';
const CONTRACT_VERSION = '1.0.0';
const CLASSIFICATION = 'UNTRUSTED_PROPOSAL';
const ENDPOINT = 'https://api.openai.com/v1/responses';
const MAX_MESSAGES = 128;
const MAX_CONTENT_BYTES = 256 * 1024;
const ALLOWED_ROLES = new Set(['system', 'developer', 'user', 'assistant']);
const SECRET_PATTERNS = [
  /\bsk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{16,}\b/i,
  /\bBearer\s+[A-Za-z0-9._~+/-]{16,}={0,2}\b/i,
  /\bOPENAI_API_KEY\s*[:=]\s*\S+/i,
  /-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----/
];

function assertPlainObject(value, label) {
  if (!value || typeof value !== 'object' || Array.isArray(value) ||
      (Object.getPrototypeOf(value) !== Object.prototype && Object.getPrototypeOf(value) !== null)) {
    throw new TypeError(label + ' must be a plain object');
  }
}

function containsCredentialMaterial(value) {
  return SECRET_PATTERNS.some((pattern) => pattern.test(value));
}

function deepFreeze(value) {
  if (value && typeof value === 'object' && !Object.isFrozen(value)) {
    Object.freeze(value);
    for (const child of Object.values(value)) deepFreeze(child);
  }
  return value;
}

function validateMessages(messages) {
  if (!Array.isArray(messages) || messages.length === 0 || messages.length > MAX_MESSAGES) {
    throw new TypeError('messages must contain between 1 and ' + MAX_MESSAGES + ' entries');
  }
  let totalBytes = 0;
  const normalized = messages.map((message, index) => {
    assertPlainObject(message, 'messages[' + index + ']');
    if (!ALLOWED_ROLES.has(message.role)) throw new TypeError('Unsupported message role at index ' + index);
    if (typeof message.content !== 'string' || message.content.length === 0) {
      throw new TypeError('Message content must be a non-empty string at index ' + index);
    }
    if (containsCredentialMaterial(message.content)) {
      throw new Error('Credential-like material is forbidden in provider message content');
    }
    totalBytes += Buffer.byteLength(message.content, 'utf8');
    return { role: message.role, content: message.content };
  });
  if (totalBytes > MAX_CONTENT_BYTES) throw new RangeError('Message content exceeds the lane byte limit');
  return normalized;
}

function createOpenAIAdapter({ appendEvidence } = {}) {
  if (typeof appendEvidence !== 'function') {
    throw new TypeError('appendEvidence must be a durable SCAR/evidence append function');
  }

  function record(event) {
    // Evidence failure is fail-closed: no request/response is released.
    const result = appendEvidence(Object.freeze({
      participant_id: PARTICIPANT_ID,
      provider_id: PROVIDER_ID,
      connector_id: CONNECTOR_ID,
      contract_version: CONTRACT_VERSION,
      timestamp: new Date().toISOString(),
      ...event
    }));
    if (result && typeof result.then === 'function') {
      throw new TypeError('appendEvidence must be synchronous and durable');
    }
    if (result === false || result === null) throw new Error('Evidence append rejected; operation denied');
  }

  function buildRequest(input) {
    assertPlainObject(input, 'input');
    if (typeof input.model !== 'string' || !/^[A-Za-z0-9._-]{1,128}$/.test(input.model)) {
      throw new TypeError('A valid OpenAI model identifier is required');
    }
    const messages = validateMessages(input.messages);
    const requestId = input.request_id || randomUUID();
    if (typeof requestId !== 'string' || !/^[0-9a-f-]{36}$/i.test(requestId)) {
      throw new TypeError('request_id must be a UUID');
    }

    const envelope = {
      contract_version: CONTRACT_VERSION,
      participant_id: PARTICIPANT_ID,
      provider_id: PROVIDER_ID,
      connector_id: CONNECTOR_ID,
      request_id: requestId,
      classification: CLASSIFICATION,
      execution_authority: false,
      automatic_fallback: false,
      credential_scope: 'openai_api_only',
      policy_scope: 'openai_policy',
      endpoint: ENDPOINT,
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: {
        model: input.model,
        input: messages,
        store: false,
        stream: false
      }
    };

    record({
      event_type: 'PROVIDER_REQUEST_BUILT',
      request_id: requestId,
      model: input.model,
      message_count: messages.length,
      content_bytes: messages.reduce((n, m) => n + Buffer.byteLength(m.content, 'utf8'), 0),
      classification: CLASSIFICATION,
      result: 'PASS'
    });
    return deepFreeze(envelope);
  }

  function normalizeResponse(response, requestEnvelope) {
    assertPlainObject(response, 'response');
    assertPlainObject(requestEnvelope, 'requestEnvelope');
    if (requestEnvelope.participant_id !== PARTICIPANT_ID ||
        requestEnvelope.provider_id !== PROVIDER_ID ||
        requestEnvelope.connector_id !== CONNECTOR_ID ||
        requestEnvelope.classification !== CLASSIFICATION ||
        requestEnvelope.execution_authority !== false ||
        requestEnvelope.automatic_fallback !== false) {
      throw new Error('Provider request identity or authority boundary mismatch');
    }
    if (typeof response.id !== 'string' || !/^resp_[A-Za-z0-9_-]+$/.test(response.id)) {
      throw new Error('Invalid OpenAI Responses API response identifier');
    }
    if (response.status !== 'completed') {
      throw new Error('OpenAI response is not completed: ' + String(response.status || 'unknown'));
    }

    let outputText = typeof response.output_text === 'string' ? response.output_text : '';
    if (!outputText && Array.isArray(response.output)) {
      outputText = response.output.flatMap((item) => Array.isArray(item.content) ? item.content : [])
        .filter((part) => part && part.type === 'output_text' && typeof part.text === 'string')
        .map((part) => part.text).join('');
    }
    if (!outputText) throw new Error('Completed response contains no output text');
    if (containsCredentialMaterial(outputText)) {
      throw new Error('Provider output contains credential-like material; response quarantined');
    }

    const normalized = deepFreeze({
      contract_version: CONTRACT_VERSION,
      participant_id: PARTICIPANT_ID,
      provider_id: PROVIDER_ID,
      connector_id: CONNECTOR_ID,
      request_id: requestEnvelope.request_id,
      provider_response_id: response.id,
      classification: CLASSIFICATION,
      execution_status: 'COMPLETED_UNTRUSTED',
      execution_authority: false,
      automatic_fallback: false,
      output_text: outputText
    });

    record({
      event_type: 'PROVIDER_RESPONSE_NORMALIZED',
      request_id: requestEnvelope.request_id,
      provider_response_id: response.id,
      classification: CLASSIFICATION,
      output_bytes: Buffer.byteLength(outputText, 'utf8'),
      result: 'PASS'
    });
    return normalized;
  }

  function executeLive() {
    record({ event_type: 'LIVE_CALL_BLOCKED', result: 'DENY', reason: 'LIVE_TRANSPORT_NOT_ENABLED' });
    throw new Error('Live OpenAI transport is not enabled in this provider lane');
  }

  return Object.freeze({ buildRequest, normalizeResponse, executeLive });
}

module.exports = {
  PARTICIPANT_ID,
  PROVIDER_ID,
  CONNECTOR_ID,
  CONTRACT_VERSION,
  CLASSIFICATION,
  ENDPOINT,
  createOpenAIAdapter
};
