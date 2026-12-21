---
name: akt-spisaniya
description: How to fill a DRAFT monthly Акт списания кормов (Жем-шөпті есептен шығару актісі) from kx-buhgalteria/quzhat-ulgileri/3-Zhem-Shop-Esepten-Shygaru-Aktisi.docx for one buyer entity and one month. Preloaded into the document-drafter agent; use whenever a feed write-off act is requested.
user-invocable: false
---

# Filling an Акт списания кормов draft

## 1. Who issues it, and what it proves
- The act is made by the **entity that owns and feeds the livestock** (a ТОО or the ПК that bought the feed), not by the КХ that sold it.
- It writes off feed **actually consumed** in one month, by a commission (head, accountant, herdsman) who sign it.
- The feed must already be on that entity's books: received under a З-2 waybill. You cannot write off more than was received, minus earlier write-offs.

## 2. Collect the facts (from the notes only)

| Field (template) | Source | If missing |
|---|---|---|
| Act № (first paragraph) | request / notes | `[НЕ В ЗАМЕТКАХ: акт №]` |
| Organisation, approving head (table 1) | the buyer's profile | placeholder |
| Period, date, barn / site (table 2) | request; barn from the profile | placeholder |
| Livestock heads by kind (table 3) | the buyer's profile, livestock section, for that month | placeholder - never take heads from the feed allocation's "conditional heads" (those are weighted units, not animals) |
| Feed lines: name, unit, quantity consumed (table 4) | a feeding / consumption record in the notes | placeholder |
| Unit price (table 4) | the **buyer's purchase price** from its З-2 / invoice (that is the book value of the feed for the buyer) | placeholder |
| Commission names (table 5, first paragraphs) | the profile | placeholder |

Rules:
- **Never estimate consumption** from norms × heads × days unless the user asks; then label every such line `ESTIMATE` and show the formula and the source of the norm.
- The price is the buyer's cost, **not** the КХ cost price and not a market price you looked up.
- Amount in words: write it only if the total is complete; otherwise leave the line as is.

## 3. Make the draft with the helper

```
python .claude/skills/akt-spisaniya/fill_akt_spisaniya.py --template kx-buhgalteria/quzhat-ulgileri/3-Zhem-Shop-Esepten-Shygaru-Aktisi.docx --data agent-output/drafts/<entity>-<YYYY-MM>/akt-data.json --out agent-output/drafts/<entity>-<YYYY-MM>/Akt-spisaniya-<entity>-<YYYY-MM>.docx
```

JSON keys (all optional except `lines`):
```json
{
  "act_no": "...", "org_name": "...", "head": "...",
  "period": "YYYY-MM", "date": "DD.MM.YYYY", "site": "...",
  "heads": {"sheep_goats": 0, "cattle": 0, "horses": 0},
  "lines": [{"name": "Шөп (пресс)", "unit": "пресс", "qty": 0, "price": 0, "animals": "..."}],
  "received_to_date": {"Шөп (пресс)": 0},
  "written_off_before": {"Шөп (пресс)": 0}
}
```
The script fills only the draft copy, computes each line sum and the total in code, checks that nothing exceeds `received_to_date - written_off_before`, and lists every placeholder left. It refuses to write inside `kx-buhgalteria/`.

## 4. Check before you report
1. Re-open the output and print the filled cells; compare with the JSON and the sources.
2. Each sum = qty × price; total = Σ sums.
3. Write `README.md` next to the draft: each value and its source (file, line), the placeholders, and the over-write-off check.

## 5. Accounting (explain, do not post)
Write-off of consumed feed: Дт cost of livestock / production (per the entity's chart of accounts) - Кт inventory of feed (1310 in the standard chart). Name the accounts as the notes do; if the notes give none, say "not in the notes".
