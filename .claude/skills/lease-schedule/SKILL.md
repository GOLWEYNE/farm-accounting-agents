---
name: lease-schedule
description: How to read a financial lease contract's payment terms from the notes, check the official schedule (Приложение №3) when present, and - only when asked - build a clearly labelled ESTIMATE schedule with the contract's own day-count rule, plus the early-repayment cap, late-payment penalty and accounting entries per payment. Preloaded into the lease-analyst agent.
user-invocable: false
---

# Lease payment schedule

## 1. The official schedule comes first
- If the signed payment schedule (usually Приложение №3) is in the notes: copy it into a table, re-add it in code, and check: Σ principal = financed amount (cost − advance); interest per period = rate × outstanding × days / basis; dates are on working days.
- If it is **not** in the notes: say `not in the notes`, list what is needed (schedule, advance amount, acceptance-act date), and stop there unless the user asks for an estimate.

## 2. Terms to collect (each with file and line)
financed cost; advance (аванстық жарна); term in months; rate (check figures **and** words); payment frequency; principal method (equal shares / annuity); day-count basis (e.g. 360/30, "31st day not counted"); start of interest (usually the acceptance-act date); holiday rule (e.g. pay on the previous working day); early-repayment limits; penalty rate; order in which payments are applied.
If the rate in figures and in words differ, compute **both** and ask which is valid. Never pick one.

## 3. ESTIMATE (only on request)
```
python .claude/skills/lease-schedule/lease_schedule.py --principal <cost> --advance <adv or 0> --rate <percent> --months <term> --per-year <payments per year> --start <DD.MM.YYYY> --method equal-principal --basis 360 [--rate2 <other percent>] [--out agent-output/lease/estimate.md]
```
- `--start` must be a date from the notes (acceptance act). If it is unknown, use the delivery deadline and say so: every date is then an assumption.
- The script uses 30/360 (each month = 30 days, year = 360) and equal principal by default; `--method annuity` exists but use it only if the contract says annuity.
- Dates falling on Saturday/Sunday move to the previous Friday. Public holidays are **not** known to the script: say so.
- Every output line is labelled ESTIMATE. Never present it as the lessor's schedule.

## 4. Checks to add to the answer
- **Early repayment cap:** if the contract limits payments in the first N months (e.g. ≤ X % of total cost), compute the cap in code and compare with the planned payments.
- **Late payment:** penalty = overdue amount × daily rate × days late; show one worked example with placeholder amounts only if the rate is in the notes.
- **Payment order:** list the contract's order (principal, interest, penalty…) - it matters for partial payments.

## 5. Accounting entries per payment (explain, do not post)
Use the account numbers written in the notes' own entry table; if none, name the accounts by meaning (lease liability, interest payable, finance expense, bank). Per payment: accrue interest (finance expense / interest payable), pay principal (lease liability / bank), pay interest (interest payable / bank); at year end move the part due within 12 months from long-term to short-term liability.
Tax effects → tax-advisor.
