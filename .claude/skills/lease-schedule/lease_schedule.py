"""ESTIMATE lease payment schedule (never the lessor's official schedule).
python lease_schedule.py --principal 1000000 --advance 0 --rate 20 --months 60 --per-year 1 --start 16.03.2027 [--rate2 25] [--method equal-principal|annuity] [--basis 360] [--out file.md]
"""
import argparse
import datetime as dt
import sys
from decimal import ROUND_HALF_UP, Decimal

sys.stdout.reconfigure(encoding="utf-8")
D = Decimal


def r2(x):
    return x.quantize(D("0.01"), rounding=ROUND_HALF_UP)


def add_months(d, m):
    y, mo = divmod(d.month - 1 + m, 12)
    y += d.year
    mo += 1
    day = min(d.day, [31, 29 if y % 4 == 0 and (y % 100 or y % 400 == 0) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][mo - 1])
    return dt.date(y, mo, day)


def prev_workday(d):
    while d.weekday() >= 5:
        d -= dt.timedelta(days=1)
    return d


def days360(a, b):
    """30/360: every month 30 days; the 31st is not counted."""
    d1, d2 = min(a.day, 30), min(b.day, 30)
    return (b.year - a.year) * 360 + (b.month - a.month) * 30 + (d2 - d1)


def schedule(principal, rate, months, per_year, start, method, basis):
    n = months * per_year // 12
    step = 12 // per_year
    out, bal, prev = [], principal, start
    rp = rate / D(100)
    if method == "annuity":
        i = rp / per_year
        pay = r2(principal * i / (1 - (1 + i) ** -n))
    for k in range(1, n + 1):
        due = add_months(start, step * k)
        days = days360(prev, due)
        interest = r2(bal * rp * days / basis)
        if method == "annuity":
            princ = bal if k == n else pay - interest
        else:
            princ = bal if k == n else r2(principal / n)
        bal = bal - princ
        out.append((k, prev_workday(due), due, days, princ, interest, princ + interest, bal))
        prev = due
    return out


def table(rows, rate):
    lines = [f"### ESTIMATE at {rate}% (not the lessor's schedule)", "",
             "| # | Pay date (working day) | Period end | Days (30/360) | Principal | Interest | Payment | Balance after |",
             "|---:|---|---|---:|---:|---:|---:|---:|"]
    for k, pay, due, days, p, i, t, b in rows:
        lines.append(f"| {k} | {pay:%d.%m.%Y} | {due:%d.%m.%Y} | {days} | {p:,.2f} | {i:,.2f} | {t:,.2f} | {b:,.2f} |")
    sp = sum(r[4] for r in rows)
    si = sum(r[5] for r in rows)
    lines.append(f"| | **Total** | | | **{sp:,.2f}** | **{si:,.2f}** | **{sp + si:,.2f}** | |")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--principal", required=True)
    ap.add_argument("--advance", default="0")
    ap.add_argument("--rate", required=True)
    ap.add_argument("--rate2")
    ap.add_argument("--months", type=int, required=True)
    ap.add_argument("--per-year", type=int, required=True)
    ap.add_argument("--start", required=True, help="DD.MM.YYYY - acceptance act date if known")
    ap.add_argument("--method", default="equal-principal", choices=["equal-principal", "annuity"])
    ap.add_argument("--basis", type=int, default=360)
    ap.add_argument("--out")
    a = ap.parse_args()
    if 12 % a.per_year or (a.months * a.per_year) % 12:
        sys.exit("months × per-year must give whole periods")

    financed = D(a.principal) - D(a.advance)
    start = dt.datetime.strptime(a.start, "%d.%m.%Y").date()
    parts = [f"Financed amount: {financed:,.2f} (cost {D(a.principal):,.2f} − advance {D(a.advance):,.2f})",
             f"Start: {start:%d.%m.%Y}; method: {a.method}; day count 30/{a.basis}; weekends moved to the previous Friday; public holidays NOT applied.", ""]
    for rate in [a.rate] + ([a.rate2] if a.rate2 else []):
        parts.append(table(schedule(financed, D(rate), a.months, a.per_year, start, a.method, a.basis), rate))
        parts.append("")
    text = "\n".join(parts)
    print(text)
    if a.out:
        open(a.out, "w", encoding="utf-8").write(text + "\n")
        print("saved:", a.out)


if __name__ == "__main__":
    main()
