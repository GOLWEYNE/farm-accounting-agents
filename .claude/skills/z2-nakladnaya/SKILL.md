---
name: z2-nakladnaya
description: How to fill a DRAFT Накладная на отпуск запасов на сторону (форма З-2) from the template kx-buhgalteria/quzhat-ulgileri/2-Nakladnoy-Z-2.xlsx for one feed delivery from the КХ to a buyer. Preloaded into the document-drafter agent; use whenever a З-2 waybill draft is requested.
---

# Filling a З-2 waybill draft

A З-2 is made for **one delivery (партия)**: one date, one buyer, the goods actually released.
The seasonal allocation table in the notes is NOT a delivery; it is only the upper limit per buyer.

## 1. Collect the facts first (from the notes only)

| Field | Where it comes from | If missing |
|---|---|---|
| Sender name, БИН | already printed in the template (the КХ); check against `kx-profili.md` | flag a mismatch |
| Buyer name, БИН | the buyer's profile `too-*-profili.md` / `pk-*-profili.md`, or `ozara-esep-erezhesi.md` | placeholder |
| Delivery date, document № | the request or the notes | placeholder `[НЕ В ЗАМЕТКАХ: күні / №]` |
| Goods (бидай, жүгері-кебек, шөп) | the request + `kx-zhem-shop-*.md` | ask |
| Quantity released | the request or a delivery record in the notes | placeholder |
| Unit | шөп: `пресс`; grain: as the notes state it. The notes may give grain only in tenge (cost), not in kg/tonnes | placeholder, never convert |
| Unit price (ҚҚС-сыз) | an **approved** price in the notes. Hay at cost has a price per press in the feed note; grain usually has none | placeholder `[НЕ В ЗАМЕТКАХ: баға]` |
| Contract № and date (Негіздеме) | the signed Договор поставки in the notes | placeholder |
| Responsible person, transport/ТТН | the request or the notes | placeholder |

Rules:
- **Never use the values on the sheet "Мысал …"** (example quantities and per-kg prices). They are an illustration, not facts.
- The allocation table is at **cost (өзіндік құн)**. The notes say related-party sales need a market price. If no approved price is in the notes, say so in QUESTIONS and keep the price a placeholder, or, only if the user asks for a draft at cost, fill the cost price and write "at cost - market price not approved" in the README.
- A delivery must not exceed what is left of the buyer's allocation. Check it in code.
- Copy every number from the source **by reading it again** just before writing it. Print the source value next to the written value.

## 2. Make the draft with the helper script

Write a JSON file with the facts (missing ones simply left out), then run the helper:

```
python .claude/skills/z2-nakladnaya/fill_z2.py --template kx-buhgalteria/quzhat-ulgileri/2-Nakladnoy-Z-2.xlsx --data agent-output/drafts/<buyer>-<period>/z2-data.json --out agent-output/drafts/<buyer>-<period>/Z-2-<buyer>-<date>.xlsx
```

JSON keys (all optional except `lines`):
```json
{
  "doc_no": "...", "doc_date": "DD.MM.YYYY",
  "buyer_name": "...", "buyer_bin": "...",
  "responsible": "...", "transport": "...",
  "contract_no": "...", "contract_date": "DD.MM.YYYY",
  "lines": [
    {"name": "Шөп (пресс)", "code": "", "unit": "пресс", "qty_due": 0, "qty": 0, "price": 0}
  ]
}
```
A line without `qty` or `price` keeps an empty cell and is listed as a placeholder. The script:
- copies the template, fills the sheet "З-2 Үлгі (Бос)" only, and **removes the example sheet** from the copy;
- never writes into `kx-buhgalteria/`;
- keeps the template's formulas (`=F*G`, `=SUM`) and prints the line totals it expects;
- prints every placeholder left.

## 3. Check before you report
1. Open the output with openpyxl and print every filled cell; compare with your JSON.
2. Total = Σ qty × price, computed in Python.
3. Remaining allocation after this delivery ≥ 0.
4. Write `README.md` in the draft folder: each value with its source (file, section), and the placeholders.

## 4. What the З-2 does NOT cover (mention, do not do)
- ЭСФ "Без НДС" and its deadline, cash limits → tax-advisor.
- The buyer's Акт списания кормов at month end → a separate document.
