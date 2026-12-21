"""Register checks for land, machinery and livestock. Usage:
python register_checks.py <register.json>
Prints a markdown report. Reads only the given JSON.
"""
import datetime as dt
import json
import re
import sys
from collections import defaultdict
from decimal import Decimal

sys.stdout.reconfigure(encoding="utf-8")


def groups(cad):
    return [g for g in re.split(r"[:\-\s/]+", str(cad).strip()) if g]


def digits(cad):
    return re.sub(r"\D", "", str(cad))


def near(a, b):
    ga, gb = groups(a), groups(b)
    if len(ga) == len(gb) and sum(x != y for x, y in zip(ga, gb)) == 1:
        return "one group differs"
    da, db = digits(a), digits(b)
    if da == db:
        return "same digits, different separators"
    if len(da) == len(db) and sum(x != y for x, y in zip(da, db)) == 1:
        return "one digit differs"
    return None


def dec(x):
    return Decimal(str(x))


def main():
    reg = json.load(open(sys.argv[1], encoding="utf-8"))
    out = []
    today = dt.date.today()

    plots = reg.get("plots", [])
    if plots:
        out.append("## Land")
        by = defaultdict(list)
        for p in plots:
            if p.get("cadastral"):
                by[digits(p["cadastral"])].append(p)
        dups = [v for v in by.values() if len(v) > 1]
        out.append(f"### Exact duplicate cadastral numbers: {len(dups)}")
        for v in dups:
            out.append("- " + " / ".join(f"№{p['no']} (line {p.get('line')}) {p['cadastral']} {p.get('area')} ha" for p in v))
        cads = [p for p in plots if p.get("cadastral")]
        nears = []
        for i in range(len(cads)):
            for j in range(i + 1, len(cads)):
                a, b = cads[i], cads[j]
                if digits(a["cadastral"]) == digits(b["cadastral"]):
                    continue
                why = near(a["cadastral"], b["cadastral"])
                if why:
                    nears.append(f"- №{a['no']} {a['cadastral']} vs №{b['no']} {b['cadastral']}: {why}")
        out.append(f"### Near-duplicates: {len(nears)}")
        out += nears
        nums = sorted({int(p["no"]) for p in plots if str(p.get("no", "")).isdigit()})
        if nums:
            gaps = sorted(set(range(nums[0], nums[-1] + 1)) - set(nums))
            out.append(f"### Numbering gaps (№{nums[0]}–№{nums[-1]}): {gaps or 'none'}")
        out.append("### Totals (written vs computed)")
        out.append("| Section | Written | Computed | Difference |\n|---|---:|---:|---:|")
        sec = defaultdict(Decimal)
        for p in plots:
            if p.get("area") not in (None, ""):
                sec[p.get("section", "-")] += dec(p["area"])
        for s, w in (reg.get("section_totals") or {}).items():
            c = sec.get(s, Decimal(0))
            out.append(f"| {s} | {w} | {c} | {c - dec(w)} |")
        if reg.get("grand_total") is not None:
            c = sum(sec.values(), Decimal(0))
            out.append(f"| **All** | {reg['grand_total']} | {c} | {c - dec(reg['grand_total'])} |")
        miss = [f"№{p['no']}: {', '.join(k for k in ('cadastral', 'area', 'purpose', 'doc') if not p.get(k))}"
                for p in plots if any(not p.get(k) for k in ("cadastral", "area", "purpose", "doc"))]
        out.append(f"### Plots with missing fields: {len(miss)}")
        out += [f"- {m}" for m in miss]
        fut = []
        for p in plots:
            try:
                d = dt.datetime.strptime(p.get("doc_date", ""), "%d.%m.%Y").date()
                if d > today:
                    fut.append(f"- №{p['no']}: document date {p['doc_date']} is after today")
            except ValueError:
                pass
        if fut:
            out.append("### Future document dates")
            out += fut

    machines = reg.get("machines", [])
    if machines:
        out.append("## Machinery")
        for key in ("vin", "plate", "serial"):
            seen = defaultdict(list)
            for m in machines:
                if m.get(key):
                    seen[re.sub(r"\s", "", str(m[key])).upper()].append(m)
            d = [v for v in seen.values() if len(v) > 1]
            out.append(f"### Duplicate {key}: {len(d)}")
            for v in d:
                out.append("- " + " / ".join(f"№{m['no']} {m.get('name', '')} (line {m.get('line')})" for m in v))
        bad = []
        for m in machines:
            v = re.sub(r"\s", "", str(m.get("vin") or "")).upper()
            if v and (len(v) != 17 or re.search(r"[IOQ]", v)):
                bad.append(f"- №{m['no']} {m.get('name', '')}: VIN '{v}' ({len(v)} chars{', contains I/O/Q' if re.search(r'[IOQ]', v) else ''})")
        out.append(f"### VIN format problems: {len(bad)} (non-vehicle equipment may have no VIN)")
        out += bad
        nop = [f"- №{m['no']} {m.get('name', '')}" for m in machines if not m.get("passport")]
        out.append(f"### No tech passport: {len(nop)}")
        out += nop

    live = reg.get("livestock") or {}
    if live:
        out.append("## Livestock")
        out.append("| Kind | Profile | Other file | Difference | Other source |\n|---|---:|---:|---:|---|")
        for k, v in live.items():
            a, b = v.get("profile"), v.get("other_file")
            diff = (b - a) if isinstance(a, (int, float)) and isinstance(b, (int, float)) else "n/a"
            out.append(f"| {k} | {a if a is not None else 'empty'} | {b if b is not None else 'empty'} | {diff} | {v.get('other_source', '')} |")

    print("\n".join(out) if out else "Register is empty.")


if __name__ == "__main__":
    main()
