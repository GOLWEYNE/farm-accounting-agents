"""Fill a DRAFT З-2 waybill from the template. Usage:
python fill_z2.py --template <2-Nakladnoy-Z-2.xlsx> --data <data.json> --out <draft.xlsx>
Writes only the output file; refuses to write inside kx-buhgalteria/.
"""
import argparse
import json
import os
import shutil
import sys

import openpyxl

sys.stdout.reconfigure(encoding="utf-8")

BLANK_SHEET = "З-2 Үлгі (Бос)"
FIRST_LINE_ROW, LAST_LINE_ROW = 13, 20
PH = "[НЕ В ЗАМЕТКАХ: {}]"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--template", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    out_abs = os.path.abspath(a.out)
    if "kx-buhgalteria" in out_abs.replace("\\", "/").split("/"):
        sys.exit("Refusing to write inside kx-buhgalteria/. Save drafts in agent-output/.")
    if os.path.abspath(a.template) == out_abs:
        sys.exit("Output must not be the template.")

    data = json.load(open(a.data, encoding="utf-8"))
    os.makedirs(os.path.dirname(out_abs) or ".", exist_ok=True)
    shutil.copyfile(a.template, out_abs)

    wb = openpyxl.load_workbook(out_abs)
    if BLANK_SHEET not in wb.sheetnames:
        sys.exit(f"Sheet '{BLANK_SHEET}' not found; template changed? Sheets: {wb.sheetnames}")
    for name in list(wb.sheetnames):
        if name != BLANK_SHEET:
            del wb[name]  # drop the example sheet so its sample values cannot leak into a draft
    ws = wb[BLANK_SHEET]
    placeholders = []

    def val(key, label):
        v = data.get(key)
        if v in (None, ""):
            placeholders.append(label)
            return PH.format(label)
        return v

    ws["F6"] = val("doc_no", "құжат №")
    ws["G6"] = val("doc_date", "күні")
    ws["C9"] = f"{val('buyer_name', 'сатып алушы')}\nБИН: {val('buyer_bin', 'сатып алушының БИН')}"
    ws["E9"] = val("responsible", "жауапты тұлға")
    ws["G9"] = val("transport", "көлік / ТТН")
    ws["A24"] = (
        f"Негіздеме (Основание): Жем-шөп жеткізу шарты № {val('contract_no', 'шарт №')} "
        f"{val('contract_date', 'шарт күні')}"
    )

    lines = data.get("lines") or []
    if len(lines) > LAST_LINE_ROW - FIRST_LINE_ROW + 1:
        sys.exit("Too many lines for one З-2 sheet (max 8).")
    total = 0
    complete = True
    for i, ln in enumerate(lines):
        r = FIRST_LINE_ROW + i
        ws[f"B{r}"] = ln.get("name") or PH.format("атауы")
        ws[f"C{r}"] = ln.get("code") or None
        ws[f"D{r}"] = ln.get("unit") or PH.format("өлшем бірлігі")
        if ln.get("qty_due") not in (None, ""):
            ws[f"E{r}"] = ln["qty_due"]
        for key, col, label in (("qty", "F", "саны"), ("price", "G", "бағасы")):
            v = ln.get(key)
            if v in (None, ""):
                placeholders.append(f"line {i + 1} {label}")
                complete = False
            else:
                ws[f"{col}{r}"] = v
        if ln.get("qty") not in (None, "") and ln.get("price") not in (None, ""):
            line_sum = ln["qty"] * ln["price"]
            total += line_sum
            print(f"line {i + 1}: {ln.get('name')} {ln['qty']} × {ln['price']} = {line_sum}")
    wb.save(out_abs)

    print("saved:", out_abs)
    print("expected total (ҚҚС-сыз):", total if complete else f"{total} (incomplete - some lines have placeholders)")
    print("placeholders:", placeholders or "none")


if __name__ == "__main__":
    main()
