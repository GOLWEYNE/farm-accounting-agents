#!/usr/bin/env node
// Installs Claude Code hooks so the agents of a project appear in the Agent Office.
//
//   node agent-office/install-hooks.js [projectDir]     install (default: parent folder of agent-office/)
//   node agent-office/install-hooks.js --remove [dir]   remove the office hooks again
//   node agent-office/install-hooks.js --send           (used by the hooks) read a hook payload on stdin
//                                                        and POST it to the office server; never fails the hook
//
// Hooks go into <projectDir>/.claude/settings.local.json (personal, not committed).
// The server address comes from AGENT_OFFICE_URL (default http://127.0.0.1:8787).

'use strict';
const fs = require('fs');
const path = require('path');
const http = require('http');

const EVENTS = [
  'SessionStart', 'UserPromptSubmit', 'PreToolUse', 'PostToolUse', 'PostToolUseFailure',
  'PermissionRequest', 'Notification', 'SubagentStart', 'SubagentStop', 'Stop', 'SessionEnd',
];
const MARK = 'agent-office/install-hooks.js --send';

function send() {
  const target = new URL('/hook', process.env.AGENT_OFFICE_URL || 'http://127.0.0.1:8787');
  const chunks = [];
  process.stdin.on('data', (c) => chunks.push(c));
  process.stdin.on('end', () => {
    const body = Buffer.concat(chunks);
    const req = http.request(target, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Content-Length': body.length },
      timeout: 800,
    }, (res) => { res.resume(); res.on('end', () => process.exit(0)); });
    req.on('error', () => process.exit(0));      // office not running: ignore
    req.on('timeout', () => { req.destroy(); process.exit(0); });
    req.end(body);
  });
  setTimeout(() => process.exit(0), 1500).unref();
}

function install(projectDir, remove) {
  const dir = path.resolve(projectDir);
  const file = path.join(dir, '.claude', 'settings.local.json');
  let settings = {};
  if (fs.existsSync(file)) {
    try { settings = JSON.parse(fs.readFileSync(file, 'utf8')); }
    catch (e) { console.error('Cannot parse ' + file + ': ' + e.message); process.exit(1); }
  }
  settings.hooks = settings.hooks || {};
  const script = path.join(__dirname, 'install-hooks.js').replace(/\\/g, '/');
  const command = `node "${script}" --send`;

  for (const ev of EVENTS) {
    // drop earlier office hooks, keep everything else the user has
    const groups = (settings.hooks[ev] || [])
      .map((g) => Object.assign({}, g, { hooks: (g.hooks || []).filter((h) => !String(h.command || '').includes(MARK)) }))
      .filter((g) => g.hooks.length);
    if (!remove) {
      const group = { hooks: [{ type: 'command', command, timeout: 5 }] };
      if (ev === 'PreToolUse' || ev === 'PostToolUse' || ev === 'PostToolUseFailure' || ev === 'PermissionRequest') group.matcher = '*';
      groups.push(group);
    }
    if (groups.length) settings.hooks[ev] = groups; else delete settings.hooks[ev];
  }
  if (!Object.keys(settings.hooks).length) delete settings.hooks;

  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, JSON.stringify(settings, null, 2) + '\n');
  console.log((remove ? 'Removed' : 'Installed') + ' Agent Office hooks in ' + file);
  if (!remove) console.log('Start the office with: node "' + path.join(__dirname, 'server.js') + '"  ->  http://localhost:8787');
}

const args = process.argv.slice(2);
if (args.includes('--send')) send();
else {
  const remove = args.includes('--remove');
  const dir = args.find((a) => !a.startsWith('--')) || path.join(__dirname, '..');
  install(dir, remove);
}
