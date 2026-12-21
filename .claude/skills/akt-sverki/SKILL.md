---
name: akt-sverki
description: How to prepare the data for an Акт сверки взаиморасчётов between the КХ (seller) and one buyer (ТОО / ПК), including the mirror-accounting check and the rounding rule. Preloaded into the intercompany-reconciler agent; use whenever a reconciliation statement, a balance between two group entities, or a mirror check is requested.
---

# Акт сверки взаиморасчётов (draft data)

## 1. What an Акт сверки contains
One statement per pair (КХ ↔ one buyer) for one period (quarter or year end, per the notes and the contract).

| Block | Content |
|---|---|
| Header | parties, БИН, contract № and date, period from–to |
| Opening balance | who owes whom on the first day (Дебет / Кредит) |
| Movements | one row per document, in date order: date, document type and №, amount on the seller side, amount on the buyer side |
| Turnover | totals of debit and credit for the period |
| Closing balance | in favour of whom, the amount, in figures and words |

Documents that create rows:
- **Накладная З-2** (delivery) → increases the buyer's debt;
- **payment order (төлем тапсырмасы)** → reduces it;
- returns, corrections, offsets → only if documented in the notes.

Layout (both sides in one table):

| № | Date | Document | КХ: Дебет | КХ: Кредит | Buyer: Дебет | Buyer: Кредит |
|---|---|---|---:|---:|---:|---:|

The КХ debit for a delivery must equal the buyer's credit for the same document (mirror rule).

## 2. Procedure
1. Find in the notes, for this buyer and period: contract, every delivery (date, З-2 №, amount), every payment (date, amount), opening balance.
2. Anything missing → write `not in the notes` in that cell and add it to QUESTIONS. **Never fill a balance from the allocation table**: the allocation is a plan at cost, not a delivery.
3. Compute in Python: opening ± movements = closing, on both sides; check both sides give the same closing balance.
4. Mirror check per document: same date, same amount, same document number on both sides. List every mismatch with both values and sources.
5. Save the script and a markdown table to `agent-output/reconciliation/akt-sverki-<buyer>-<period>.md`.

## 3. Rounding rule (until the accountant decides one)
- Compute with exact values (Decimal), round only the final amounts to whole tenge (0,5 up).
- When a table in the notes uses rounded shares, show **three** columns: exact share, stated (rounded) share, value in the notes, and the difference. Do not pick a method yourself; ask in QUESTIONS which one is approved.
- If amounts were rounded to bigger steps (1 000 tg, 10 press) with a balancing adjustment, name the cell and the size of the adjustment.

## 4. Copying numbers
Re-read every number from the source file just before using it, and print `source value → used value` in the script output. A copied number that differs from the source is a defect, even if the final result is right.

## 5. Output
```
## Акт сверки (draft) - <buyer> - <period>
<table>
Closing balance: ... in favour of ...
## Mirror check
## Not in the notes
## QUESTIONS
```
The draft is for the accountant to check and sign. Never send it to the counterparty.
