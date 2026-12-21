---
name: asset-register-checks
description: Checklist and helper script for auditing asset registers in the entity profiles - land plots (cadastral numbers, areas, sections, numbering), machinery (VIN, plates, serials) and livestock - for duplicates, near-duplicates, numbering gaps, totals and missing documents. Preloaded into the asset-registry-auditor agent.
user-invocable: false
---

# Asset register checks

## 1. Put the register into JSON first
Copy each register table from the profile into `agent-output/asset-audit/<entity>-register.json`, **re-reading every value from the file** (keep the source line):

```json
{
  "plots": [{"no": "1", "line": 0, "section": "...", "cadastral": "..", "area": 0.0, "purpose": "...", "doc": "...", "doc_date": "DD.MM.YYYY"}],
  "section_totals": {"<section>": 0.0},
  "grand_total": 0.0,
  "machines": [{"no": "1", "line": 0, "name": "...", "vin": "...", "plate": "...", "serial": "...", "passport": "...", "owner_note": "..."}],
  "livestock": {"<kind>": {"profile": 0, "other_file": 0, "other_source": "..."}}
}
```
Leave a field out if the profile has no value. Never fill one in.

## 2. Run the helper
```
python .claude/skills/asset-register-checks/register_checks.py agent-output/asset-audit/<entity>-register.json
```
It prints a markdown report:
- **Land:** exact duplicate cadastral numbers; near-duplicates (same groups except one, or one digit different, after normalising `:`/`-`); numbering gaps (missing plot numbers); section subtotals and grand total, written vs computed; plots without a document or purpose.
- **Machinery:** duplicate VIN / plate / serial; VIN not 17 characters or containing I, O, Q; missing tech passport.
- **Livestock:** count differences between the profile and other files; empty kinds.

## 3. What the script cannot decide (you report, the accountant decides)
| Finding | Severity guide | Always ask |
|---|---|---|
| Same cadastral number twice | HIGH | same parcel counted twice, or a typo? |
| Near-duplicate cadastral number | MEDIUM | which one matches the document? |
| Missing plot number in a sequence | MEDIUM | sold, cancelled, or not entered? |
| Total differs from computed | HIGH if > 0,01 | which row is wrong? |
| Machine with no documents / previous owner only | MEDIUM | ownership documents? |
| Leased equipment shown as owned | MEDIUM | lessor owns it until fully paid |
| Document dated in the future or after today | LOW | typo or planned date? |
| Same cadastral / VIN in two entities | HIGH | transferred? which entity's books? |

## 4. Scanned PDFs
Read scans in small page ranges. For each plot, compare cadastral number, area and purpose with the profile. Write `unreadable: page N, field` instead of guessing a digit.

## 5. Report
Use the agent's output format. Number the findings, give severity, file and line. Every "тексеру керек", "нақтылау керек" and ⚠ item in scope goes in its own section, even if the script found nothing there.
