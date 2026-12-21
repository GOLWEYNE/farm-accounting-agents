"""Fill a DRAFT Акт списания кормов from the template. Usage:
python fill_akt_spisaniya.py --template <3-...-Aktisi.docx> --data <data.json> --out <draft.docx>
Writes only the output file; refuses to write inside kx-buhgalteria/.
"""
import argparse
import json
import os
import shutil
import sys

import docx

sys.stdout.reconfigure(encoding="utf-8")
PH = "[НЕ В ЗАМЕТКАХ: {}]"
MAX_LINES = 5  # template table 4 has rows 1..5 for feed, row 6 = total


def set_cell(cell, text):
    """Replace a cell's text but keep the first run's formatting."""
    text = "" if text is None else str(text)
    p = cell.paragraphs[0]
    if p.runs:
        p.runs[0].text = text
        for r in p.runs[1:]:
            r.text = ""
    else:
        p.add_run(text)
    for extra in cell.paragraphs[1:]:
        for r in extra.runs:
            r.text = ""


def fmt(n):
    return f"{n:,.2f}".replace(",", " ").replace(".", ",")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--template", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    out_abs = os.path.abspath(a.out)
    if "kx-buhgalteria" in out_abs.replace("\\", "/").split("/"):
        sys.exit("Refusing to write inside kx-buhgalteria/. Save drafts in agent-output/.")
    data = json.load(open(a.data, encoding="utf-8"))
    os.makedirs(os.path.dirname(out_abs) or ".", exist_ok=True)
    shutil.copyfile(a.template, out_abs)
    d = docx.Document(out_abs)
    if len(d.tables) < 4 or len(d.tables[3].rows) < MAX_LINES + 2:
        sys.exit("Template layout changed: expected 6 tables with a 7-row feed table.")
    t_org, t_period, t_heads, t_feed = d.tables[0], d.tables[1], d.tables[2], d.tables[3]
    placeholders = []

    def val(key, label):
        v = data.get(key)
        if v in (None, ""):
            placeholders.append(label)
            return PH.format(label)
        return v

    # act number in the title paragraph
    title = d.paragraphs[0]
    full = "".join(r.text for r in title.runs)
    new = full.replace("[___]", str(val("act_no", "акт №")))
    if title.runs:
        title.runs[0].text = new
        for r in title.runs[1:]:
            r.text = ""

    set_cell(t_org.rows[0].cells[0], f"Ұйым атауы: {val('org_name', 'ұйым атауы')}")
    set_cell(t_org.rows[0].cells[1], f"БЕКІТЕМІН\n{data.get('org_name') or PH.format('ұйым атауы')} басшысы: {val('head', 'басшы')}")
    set_cell(t_period.rows[0].cells[0], f"Есепті кезең (ай): {val('period', 'кезең')}")
    set_cell(t_period.rows[0].cells[1], f"Жасалған күні: {val('date', 'күні')}")
    set_cell(t_period.rows[0].cells[2], f"Қора / учаске: {val('site', 'қора / учаске')}")

    heads = data.get("heads") or {}
    total_heads = 0
    complete_heads = True
    for i, key in enumerate(("sheep_goats", "cattle", "horses")):
        v = heads.get(key)
        if v in (None, ""):
            placeholders.append(f"мал басы: {key}")
            complete_heads = False
            set_cell(t_heads.rows[1].cells[i], PH.format("мал басы"))
        else:
            total_heads += v
            set_cell(t_heads.rows[1].cells[i], f"{v} бас")
    set_cell(t_heads.rows[1].cells[3], f"{total_heads} бас" if complete_heads else PH.format("барлығы"))

    lines = data.get("lines") or []
    if len(lines) > MAX_LINES:
        sys.exit(f"Too many feed lines (max {MAX_LINES}).")
    total, complete = 0.0, True
    received = data.get("received_to_date") or {}
    before = data.get("written_off_before") or {}
    problems = []
    for i in range(MAX_LINES):
        row = t_feed.rows[1 + i].cells
        if i >= len(lines):
            for c in (1, 2, 6):  # clear the template's sample names in unused rows
                set_cell(row[c], "")
            continue
        ln = lines[i]
        set_cell(row[1], ln.get("name") or PH.format("атауы"))
        set_cell(row[2], ln.get("unit") or PH.format("өлшем"))
        qty, price = ln.get("qty"), ln.get("price")
        set_cell(row[3], qty if qty not in (None, "") else PH.format("көлемі"))
        set_cell(row[4], fmt(price) if price not in (None, "") else PH.format("баға"))
        if qty in (None, "") or price in (None, ""):
            complete = False
            placeholders.append(f"line {i + 1}: {'qty' if qty in (None, '') else 'price'}")
            set_cell(row[5], "")
        else:
            s = round(qty * price, 2)
            total += s
            set_cell(row[5], fmt(s))
            print(f"line {i + 1}: {ln.get('name')} {qty} × {price} = {s}")
        set_cell(row[6], ln.get("animals") or "")
        name = ln.get("name")
        if qty not in (None, "") and name in received:
            left = received[name] - before.get(name, 0)
            if qty > left:
                problems.append(f"{name}: write-off {qty} > available {left} (received {received[name]} - earlier {before.get(name, 0)})")
    set_cell(t_feed.rows[MAX_LINES + 1].cells[5], f"{fmt(total)} тг" if complete else PH.format("сомасы"))
    d.save(out_abs)

    print("saved:", out_abs)
    print("total:", fmt(total) if complete else f"{fmt(total)} (incomplete)")
    print("over-write-off check:", problems or "ok (or no receipt data given)")
    print("placeholders:", placeholders or "none")


if __name__ == "__main__":
    main()
