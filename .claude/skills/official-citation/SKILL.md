---
name: official-citation
description: How to verify a Kazakhstan tax or legal statement against official sources (adilet.zan.kz, kgd.gov.kz) and cite it with article, URL and the date checked; how to compare it with the accountant's own notes. Preloaded into the tax-advisor agent; use for every rate, threshold, deadline, exemption or article number.
---

# Verifying and citing official sources

## 1. Allowed sources
- **adilet.zan.kz** - texts of laws and codes (Налоговый кодекс, Закон о бухучёте, etc.). Primary source.
- **kgd.gov.kz** - State Revenue Committee: explanations, forms, MRP/МРП values, deadlines.
- Others (news, consultants, blogs) may help you find an article number, but are **never** cited as proof.
- `kx-buhgalteria/salyk-tiimdilik-2026.md` is the accountant's notes. It is a claim to check, not a source.

## 2. Privacy in searches
Search with generic legal words only (e.g. `site:adilet.zan.kz Налоговый кодекс порог регистрации НДС`).
Never put company names, БИН/ИИН, people's names, amounts or contract numbers into a search or a URL.

## 3. Procedure for each claim
1. Write the claim as one sentence: "the VAT registration threshold for 2026 is …".
2. Find the act on adilet.zan.kz. Open the **current edition** (check the edition date / "с изменениями по состоянию на"). If the page shows a later amendment, use the later text.
3. Find the article and paragraph. Quote at most one short phrase (under 15 words); otherwise paraphrase.
4. If the value depends on МРП/АЕК, find that year's МРП on an official page and compute the amount in code.
5. Record: act, article/paragraph, URL, edition date if shown, and **checked on: YYYY-MM-DD** (today).
6. Compare with the notes and give one status:
   - `MATCH` - same value and conditions;
   - `DIFFERENT` - show both texts; append to `agent-output/proposed-updates.md`;
   - `NOT VERIFIED` - the page could not be opened or the article not found. Say what you tried. Never fall back to memory.

## 4. Log
Append each checked claim to `agent-output/tax/verified-claims.md` (create it if missing):

| Claim | Act, article | URL | Checked on | Status | Notes say |
|---|---|---|---|---|---|

Before searching, read this log: a claim checked within the last 30 days may be reused (cite the log entry and its date). Older entries must be checked again.

## 5. In the answer
```
| Claim | Notes say | Official source (act, article, URL, checked on) | Status |
```
Then the plain-language treatment per entity, then QUESTIONS. Explain; do not decide. The accountant approves.
