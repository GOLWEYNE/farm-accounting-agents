# Farm accounting agents + Agent Office

A team of Claude Code agents for a group of related farm entities in Kazakhstan (КХ, two ТОО, ПК, ИП),
and a 3D office that shows them working in real time.

```
.claude/agents/        the 6 agents (1 lead + 5 sub-agents)
.claude/settings.json  blocks edits to kx-buhgalteria/ (agents may only read it)
kx-buhgalteria/        your notes = source of truth (NOT committed, see .gitignore)
agent-output/          everything the agents write (NOT committed)
agent-office/          server.js, install-hooks.js, index.html (the 3D office)
test-agents.ps1        runs the two acceptance tests
```

## The agents

| Agent | Job |
|---|---|
| `chief-farm-accountant` (lead) | splits the task, delegates, cross-checks, returns ONE summary + QUESTIONS |
| `document-drafter` | fills the contract / Накладная З-2 / Акт списания кормов templates (copies only) |
| `intercompany-reconciler` | mirror accounting КХ ↔ buyers, allocation by conditional heads, Акт сверки data; arithmetic in code |
| `tax-advisor` | tax treatment per entity, checked against adilet.zan.kz / kgd.gov.kz with source and date |
| `asset-registry-auditor` | land, machinery, livestock: duplicates, totals, missing documents, dates |
| `lease-analyst` | the financial lease and its supply contract: dates, deadlines, insurance, penalties, gaps |

Rules for all of them: draft, check and explain only (a human approves); never invent numbers;
"not in the notes" goes to QUESTIONS; every "тексеру керек" item is surfaced; corrections go to
`agent-output/proposed-updates.md`; every answer ends with QUESTIONS; reply in the language of your message.

### Start the lead

Claude Code must be on your PATH (`npm install -g @anthropic-ai/claude-code` if `claude` is not found):

```powershell
cd $HOME\Desktop\farm-accounting-agents
claude --agent chief-farm-accountant
```

Then just type the task, for example: `Қараша айына бірінші ТОО үшін З-2 накладной жобасын дайында`.

Run the two acceptance tests again (answers are saved in `agent-output/tests/`):

```powershell
.\test-agents.ps1
```

## The 3D office

Hosted copy (demo data until you connect your own computer): **https://farm-accounting-agents.vercel.app**
Languages: EN / ҚАЗ / РУС switch in the top bar, or `?lang=kk`, `?lang=ru`.

1. Start the server (keep this window open):

   ```powershell
   node agent-office\server.js
   ```

2. Open http://localhost:8787 . Without a server (or with `?demo=1`) the page runs **Demo data** with generic names.
3. The hooks are already installed for this folder. To install them again, or for another project:

   ```powershell
   node agent-office\install-hooks.js
   ```

   Remove them with `node agent-office\install-hooks.js --remove`. The hooks live in `.claude/settings.local.json`;
   when the office is not running they do nothing.

Settings (environment variables): `PORT` (8787), `LEAD` (display name, default "Chief Farm Accountant"),
`LEAD_SLUG` (default `chief-farm-accountant`), `AGENT_OFFICE_URL` for the hooks (default `http://127.0.0.1:8787`).

What you see: idle (sitting, screen off), working (typing, screen glows), talking (both stand at the round table,
bubble above the speaker), waiting for you (amber ring and "?"), error (red ring), delivering (the lead carries a
document to the "You" desk). Every tool call sends a dot along a dashed path to the "Tools" rack.
Click a name (or a character) to highlight it and filter the log. Drag to orbit, scroll or pinch to zoom.

Privacy: the office shows only tool names, file names and short labels. Prompts, file contents, command arguments,
amounts and long numbers (BIN/IIN, accounts) are never sent to the page; the server listens on 127.0.0.1 only.

### Send a test event by hand

Events are `{ agent, sub, kind, text, to? }`; `kind` is `start | tool | say | talk | wait | resume | error | idle | done`.
`sub` is the sub-agent's name, empty for the lead. For `talk`, `sub` is who speaks and `to` who listens.

```powershell
curl.exe -X POST http://localhost:8787/event -H "Content-Type: application/json" -d '{\"sub\":\"\",\"kind\":\"talk\",\"to\":\"Tax Advisor\",\"text\":\"Check the VAT threshold\"}'
curl.exe -X POST http://localhost:8787/event -H "Content-Type: application/json" -d '{\"sub\":\"Tax Advisor\",\"kind\":\"tool\",\"text\":\"WebFetch adilet.zan.kz\"}'
curl.exe -X POST http://localhost:8787/event -H "Content-Type: application/json" -d '{\"sub\":\"\",\"kind\":\"done\",\"text\":\"Summary delivered\"}'
```

(bash / macOS: `curl -X POST localhost:8787/event -H 'Content-Type: application/json' -d '{"sub":"","kind":"wait","text":"Needs your approval"}'`)

### Hosted page (Vercel) + your own computer

Vercel serves only `agent-office/index.html` (see `vercel.json` and `.vercelignore`); your notes never leave this computer.
To watch your real agents on the hosted page:

1. Create `agent-office/.env` (not committed) with
   `ALLOW_ORIGIN=https://farm-accounting-agents.vercel.app`
2. Start the server: `node agent-office\server.js`
3. Open the hosted page and click **Connect my computer**. If the browser asks to allow access to devices on
   your local network, click Allow. The button **Back to demo** disconnects.

Redeploy after a merge (from a clean clone of `main`, so local files are never uploaded):

```powershell
git clone https://github.com/GOLWEYNE/farm-accounting-agents.git $env:TEMP\fa-deploy; cd $env:TEMP\fa-deploy; vercel deploy --prod --yes
```

---

## Қазақша: қысқаша нұсқаулық

- **Бас агентті іске қосу:** `claude --agent chief-farm-accountant`, содан кейін тапсырманы қазақша жазыңыз. Агенттер сіз жазған тілде жауап береді, ресми нысан атаулары орысша қалады (Акт сверки, Накладная З-2).
- **Агенттер тек жоба жасайды, тексереді және түсіндіреді.** Ештеңе тапсырмайды, жібермейді, төлемейді. Түзету ұсыныстары `agent-output/proposed-updates.md` файлына жазылады, `kx-buhgalteria/` өзгермейді.
- **3D кеңсе:** `node agent-office\server.js` → http://localhost:8787 . Интернеттегі нұсқасы: https://farm-accounting-agents.vercel.app (тілді ҚАЗ деп таңдаңыз). Өз компьютеріңіздегі агенттерді көру үшін **«Компьютеріме қосылу»** батырмасын басыңыз.
- **Құпиялық:** жазбалар мен агент нәтижелері GitHub-қа да, Vercel-ге де жүктелмейді.

## Русский: краткая инструкция

- **Запуск главного агента:** `claude --agent chief-farm-accountant`, затем напишите задачу по-русски. Агенты отвечают на языке вашего сообщения, официальные названия форм остаются на русском.
- **Агенты только готовят черновики, проверяют и объясняют.** Ничего не подают, не отправляют и не оплачивают. Предложения по исправлениям пишутся в `agent-output/proposed-updates.md`, папка `kx-buhgalteria/` не меняется.
- **3D-офис:** `node agent-office\server.js` → http://localhost:8787 . Онлайн-версия: https://farm-accounting-agents.vercel.app (выберите РУС). Чтобы видеть агентов со своего компьютера, нажмите **«Подключить мой компьютер»**.
- **Конфиденциальность:** заметки и результаты агентов не загружаются ни в GitHub, ни в Vercel.
