#!/usr/bin/env node
// Agent Office server: serves index.html, streams events (SSE) and receives
// Claude Code hook payloads and manual test events. No dependencies.
//
//   GET  /         -> index.html
//   GET  /events   -> Server-Sent Events, one JSON object per message: { agent, sub, kind, text, to?, ts }
//   POST /event    -> a ready event  { agent?, sub, kind, text, to? }   (curl / tests)
//   POST /hook     -> a raw Claude Code hook payload (sent by install-hooks.js --send)
//   GET  /health   -> { ok, lead, clients }
//
// Env: PORT (default 8787), HOST (default 127.0.0.1),
//      LEAD (display name, default "Chief Farm Accountant"),
//      LEAD_SLUG (agent file name of the lead, default "chief-farm-accountant").

'use strict';
const http = require('http');
const fs = require('fs');
const path = require('path');

// optional local settings in agent-office/.env (not committed), e.g. ALLOW_ORIGIN=https://my-office.vercel.app
try { process.loadEnvFile(path.join(__dirname, '.env')); } catch (_) {}

const PORT = Number(process.env.PORT) || 8787;
const HOST = process.env.HOST || '127.0.0.1';
const LEAD = process.env.LEAD || 'Chief Farm Accountant';
const LEAD_SLUG = (process.env.LEAD_SLUG || 'chief-farm-accountant').toLowerCase();
const KINDS = new Set(['start', 'tool', 'say', 'talk', 'wait', 'resume', 'error', 'idle', 'done']);
const MAX_BODY = 1024 * 1024;
// web pages on other origins (a hosted copy of index.html) that may read the event stream
const ALLOW_ORIGINS = String(process.env.ALLOW_ORIGIN || '').split(',').map((s) => s.trim().replace(/\/$/, '')).filter(Boolean);

function cors(req, res) {
  const origin = req.headers.origin;
  if (origin && ALLOW_ORIGINS.includes(origin)) {
    res.setHeader('Access-Control-Allow-Origin', origin);
    res.setHeader('Vary', 'Origin');
    res.setHeader('Access-Control-Allow-Private-Network', 'true');
    return true;
  }
  return false;
}

const clients = new Set();
const recent = []; // last 40 events, replayed to new clients so a refreshed page is not empty

// ---------- privacy ----------
const NUM_RE = /[^\s"'«»()]+\.[A-Za-z]{1,5}\b|\d[\d\s.,'\u00a0\u202f]{2,}\d/g;
function numOrFile(m) { return /[A-Za-z]/.test(m) && /\.[A-Za-z]{1,5}$/.test(m) ? m.replace(/\d{9,}/g, '#') : '#'; }
// Only short labels leave the server: no amounts, BIN/IIN, bank details, prompts or arguments.
function clean(text, max = 60, keepDigits = false) {
  let s = String(text == null ? '' : text)
    .replace(/[\u0000-\u001f\u007f]/g, ' ')
    .replace(/\S+@\S+/g, '[email]')
    .replace(/https?:\/\/\S+/g, '[link]')
    .replace(/\bKZ[0-9A-Z]{10,}\b/gi, '[iban]')
    .replace(keepDigits ? /$^/ : NUM_RE, numOrFile) // amounts, BIN/IIN, phone numbers; file names keep short digits
    .replace(/\s+/g, ' ')
    .trim();
  if (s.length > max) s = s.slice(0, max - 1) + '…';
  return s;
}

function titleCase(slug) {
  return String(slug || '')
    .replace(/[_-]+/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

function isLead(agentType) {
  if (!agentType) return true;
  const a = String(agentType).toLowerCase();
  return a === LEAD_SLUG || a === LEAD.toLowerCase() || a === 'claude' || a === 'main' || a === 'general-purpose-main';
}

// display name for a sub-agent (from slug or free text)
function subName(agentType) {
  return clean(titleCase(agentType), 32);
}

// short, safe label for a tool call: tool name + file name only
function toolLabel(name, input) {
  input = input || {};
  let tool = String(name || 'Tool');
  const mcp = tool.match(/^mcp__(.+?)__(.+)$/);
  if (mcp) tool = 'MCP ' + mcp[2];
  const file = input.file_path || input.notebook_path || (typeof input.path === 'string' && /\.\w{1,5}$/.test(input.path) ? input.path : '');
  if (file) return { text: clean(tool + ' ' + clean(path.basename(String(file)), 48, true).replace(/\d{9,}/g, '#'), 60, true), safe: true };
  if (/^web(fetch)?$/i.test(tool) && input.url) {
    try { return clean(tool + ' ' + new URL(input.url).hostname, 60); } catch (_) {}
  }
  return clean(tool, 40);
}

function labelText(l) { return typeof l === 'object' ? l.text : l; }

// ---------- broadcasting ----------
function emit(ev) {
  const out = {
    agent: LEAD,
    sub: ev.sub ? clean(ev.sub, 32) : '',
    kind: KINDS.has(ev.kind) ? ev.kind : 'say',
    text: ev.safe ? String(ev.text) : clean(ev.text, 60),
    ts: Date.now(),
  };
  if (ev.to) out.to = clean(ev.to, 32);
  recent.push(out);
  while (recent.length > 40) recent.shift();
  const line = 'data: ' + JSON.stringify(out) + '\n\n';
  for (const res of clients) res.write(line);
  return out;
}

// ---------- hook payload -> events ----------
function fromHook(h) {
  const evName = h.hook_event_name || h.event || '';
  const agentType = h.agent_type || h.subagent_type || '';
  const lead = isLead(agentType);
  const who = lead ? '' : subName(agentType);
  const out = [];
  const push = (kind, text, extra) => out.push(Object.assign({ sub: who, kind, text }, extra || {}));

  switch (evName) {
    case 'SessionStart':
      push('start', 'Session started');
      break;
    case 'UserPromptSubmit':
      push('resume', 'New task from you');
      break;
    case 'PreToolUse': {
      const name = h.tool_name || '';
      const input = h.tool_input || {};
      if ((name === 'Task' || name === 'Agent') && input.subagent_type) {
        const target = subName(input.subagent_type);
        // the lead (or whoever delegates) talks to the sub-agent, then the sub-agent starts
        push('tool', toolLabel(name, {}));
        out.push({ sub: who, kind: 'talk', to: target, text: 'Task for ' + target });
        out.push({ sub: target, kind: 'start', text: 'Task received' });
      } else {
        const l = toolLabel(name, input);
        if (typeof l === 'object') push('tool', l.text, { safe: true });
        else push('tool', l);
      }
      break;
    }
    case 'PostToolUseFailure':
      push('error', 'Failed: ' + labelText(toolLabel(h.tool_name, h.tool_input)));
      break;
    case 'PostToolUse': {
      const r = h.tool_response;
      if (r && typeof r === 'object' && (r.is_error === true || r.success === false)) {
        push('error', 'Failed: ' + labelText(toolLabel(h.tool_name, h.tool_input)));
      }
      break;
    }
    case 'PermissionRequest':
      push('wait', 'Needs your approval');
      break;
    case 'Notification': {
      const t = String(h.notification_type || '');
      if (t === 'idle_prompt') push('wait', 'Waiting for your reply');
      else if (t === 'auth_success') break;
      else push('wait', 'Needs your attention');
      break;
    }
    case 'SubagentStart':
      if (!lead) push('start', 'Started');
      break;
    case 'SubagentStop': {
      const target = subName(agentType);
      if (agentType && !isLead(agentType)) {
        out.push({ sub: target, kind: 'talk', to: LEAD, text: 'Result ready' });
        out.push({ sub: target, kind: 'idle', text: 'Finished' });
      }
      break;
    }
    case 'Stop':
      if (lead) push('done', 'Summary delivered');
      else push('idle', 'Finished');
      break;
    case 'StopFailure':
      push('error', 'Stopped with an error');
      break;
    case 'SessionEnd':
      push('idle', 'Session ended');
      break;
    default:
      break;
  }
  return out;
}

// ---------- http ----------
function readBody(req) {
  return new Promise((resolve, reject) => {
    let size = 0;
    const chunks = [];
    req.on('data', (c) => {
      size += c.length;
      if (size > MAX_BODY) { reject(new Error('too large')); req.destroy(); return; }
      chunks.push(c);
    });
    req.on('end', () => resolve(Buffer.concat(chunks).toString('utf8')));
    req.on('error', reject);
  });
}

function json(res, code, obj) {
  res.writeHead(code, { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' });
  res.end(JSON.stringify(obj));
}

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, 'http://localhost');
  cors(req, res);

  if (req.method === 'OPTIONS') {           // preflight (incl. Private Network Access) for allowed origins only
    if (!res.getHeader('Access-Control-Allow-Origin')) { res.writeHead(403); res.end(); return; }
    res.writeHead(204, { 'Access-Control-Allow-Methods': 'GET', 'Access-Control-Max-Age': '600' });
    res.end();
    return;
  }

  if (req.method === 'GET' && (url.pathname === '/' || url.pathname === '/index.html')) {
    fs.readFile(path.join(__dirname, 'index.html'), (err, buf) => {
      if (err) return json(res, 500, { error: 'index.html missing' });
      res.writeHead(200, {
        'Content-Type': 'text/html; charset=utf-8',
        'Cache-Control': 'no-store',
        'X-Content-Type-Options': 'nosniff',
      });
      res.end(buf);
    });
    return;
  }

  if (req.method === 'GET' && url.pathname === '/events') {
    res.writeHead(200, {
      'Content-Type': 'text/event-stream; charset=utf-8',
      'Cache-Control': 'no-cache, no-transform',
      Connection: 'keep-alive',
    });
    res.write('retry: 3000\n\n');
    res.write(': connected as ' + JSON.stringify(LEAD) + '\n\n');
    for (const ev of recent) res.write('data: ' + JSON.stringify(Object.assign({ replay: true }, ev)) + '\n\n');
    clients.add(res);
    req.on('close', () => clients.delete(res));
    return;
  }

  if (req.method === 'GET' && url.pathname === '/health') {
    return json(res, 200, { ok: true, lead: LEAD, clients: clients.size });
  }

  if (req.method === 'POST' && (url.pathname === '/event' || url.pathname === '/hook')) {
    // JSON only: a web page on another site cannot send this without a preflight, which is refused
    if (!/^application\/json\b/i.test(req.headers['content-type'] || '')) return json(res, 415, { error: 'Content-Type must be application/json' });
    let data;
    try { data = JSON.parse((await readBody(req)) || '{}'); } catch (e) { return json(res, 400, { error: 'invalid JSON' }); }
    if (url.pathname === '/hook' || data.hook_event_name) {
      const evs = fromHook(data).map(emit);
      return json(res, 200, { ok: true, emitted: evs.length });
    }
    // ready-made event: { agent, sub, kind, text, to }. The agent field is always the LEAD;
    // a sub equal to the lead name (or "Claude") means the lead itself.
    let sub = data.sub || '';
    if (sub && isLead(sub)) sub = '';
    if (!KINDS.has(data.kind)) return json(res, 400, { error: 'kind must be one of ' + [...KINDS].join(', ') });
    const ev = emit({ sub, kind: data.kind, text: data.text, to: data.to });
    // a delegation sent by hand ("talk" from the lead to a sub) also wakes the sub-agent up
    if (data.kind === 'talk' && !sub && data.to && !isLead(data.to)) emit({ sub: data.to, kind: 'start', text: 'Task received' });
    return json(res, 200, { ok: true, event: ev });
  }

  json(res, 404, { error: 'not found' });
});

// keep SSE connections alive through proxies
setInterval(() => { for (const res of clients) res.write(': ping\n\n'); }, 15000).unref();

if (require.main === module) {
  server.listen(PORT, HOST, () => {
    console.log(`Agent Office: http://localhost:${PORT}  (lead: ${LEAD})`);
    if (ALLOW_ORIGINS.length) console.log('Hosted pages allowed to read events: ' + ALLOW_ORIGINS.join(', '));
  });
}

module.exports = { fromHook, clean, toolLabel, server };
