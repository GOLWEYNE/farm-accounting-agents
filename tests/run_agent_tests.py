"""Runs the agent test set and checks the answers.

The test cases live in agent-tests/cases.json (NOT committed: they contain real expected values).
Each case:
  {"id": "...", "prompt": "...",
   "must": ["regex", ...],            every regex must match the answer (case-insensitive)
   "must_not": ["regex", ...],        none may match
   "lang": "ru" | "kk" | "en",        optional: most letters of the answer must be in that script
   "files": ["glob", ...],            optional: a new file matching each glob must appear (relative to the project)
   "xlsx_forbidden_values": [95, 110] optional: no cell of the new .xlsx files may hold these values
   "clean": ["agent-output/drafts/x"] optional: moved (not deleted) into the run folder before the case starts
  }

Usage:
  python tests/run_agent_tests.py [--claude PATH] [--only id1,id2] [--jobs 3]
Results: agent-output/test-runs/<timestamp>/ (one .md per case + summary.md)
"""
import argparse
import concurrent.futures as cf
import datetime as dt
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALLOWED = [
    "Read", "Grep", "Glob", "Write", "Edit", "Agent", "Skill", "WebSearch", "WebFetch",
    "Bash(python:*)", "Bash(python3:*)", "Bash(py:*)", "Bash(pip:*)", "Bash(mkdir:*)",
    "Bash(ls:*)", "Bash(cd:*)", "Bash(cat:*)",
]


def script_share(text, lang):
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return 0.0
    cyr = sum(1 for c in letters if "\u0400" <= c <= "\u04ff")
    share_cyr = cyr / len(letters)
    if lang in ("ru", "kk"):
        return share_cyr
    return 1 - share_cyr


def new_files(patterns, since):
    found = {}
    for pat in patterns:
        hits = [p for p in glob.glob(os.path.join(ROOT, pat), recursive=True) if os.path.getmtime(p) >= since]
        found[pat] = hits
    return found


def xlsx_bad_values(files, forbidden):
    try:
        import openpyxl
    except ImportError:
        return ["openpyxl not installed"]
    bad = []
    for f in files:
        if not f.endswith(".xlsx"):
            continue
        wb = openpyxl.load_workbook(f)
        for ws in wb:
            for row in ws.iter_rows():
                for c in row:
                    if isinstance(c.value, (int, float)) and c.value in forbidden:
                        bad.append(f"{os.path.basename(f)}!{ws.title}!{c.coordinate}={c.value}")
    return bad


def run_case(case, claude, outdir):
    for rel in case.get("clean", []):
        src = os.path.join(ROOT, rel)
        if os.path.exists(src):
            dst = os.path.join(outdir, "_previous", case["id"], os.path.basename(rel.rstrip("/")))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.move(src, dst)
    started = time.time()
    cmd = [claude, "--agent", "chief-farm-accountant", "-p", case["prompt"], "--allowedTools", *ALLOWED]
    try:
        p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1800)
        answer = p.stdout.strip() or p.stderr.strip()
    except subprocess.TimeoutExpired:
        answer = "TIMEOUT"
    took = time.time() - started

    fails = []
    for rx in case.get("must", []):
        if not re.search(rx, answer, re.I | re.S):
            fails.append(f"missing: /{rx}/")
    for rx in case.get("must_not", []):
        m = re.search(rx, answer, re.I | re.S)
        if m:
            fails.append(f"forbidden: /{rx}/ matched '{m.group(0)[:40]}'")
    if case.get("lang"):
        share = script_share(answer, case["lang"])
        if share < 0.5:
            fails.append(f"language: only {share:.0%} of letters in the expected script ({case['lang']})")
    created = []
    if case.get("files"):
        for pat, hits in new_files(case["files"], started).items():
            if not hits:
                fails.append(f"no new file: {pat}")
            created += hits
    if case.get("xlsx_forbidden_values") and created:
        for b in xlsx_bad_values(created, case["xlsx_forbidden_values"]):
            fails.append(f"forbidden value in draft: {b}")

    with open(os.path.join(outdir, f"{case['id']}.md"), "w", encoding="utf-8") as f:
        f.write(f"# {case['id']}\n\n**Prompt:** {case['prompt']}\n\n**Result:** {'PASS' if not fails else 'FAIL'} ({took:.0f}s)\n\n")
        for x in fails:
            f.write(f"- {x}\n")
        f.write("\n---\n\n" + answer + "\n")
    return case["id"], fails, took


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--claude", default="claude")
    ap.add_argument("--cases", default=os.path.join(ROOT, "agent-tests", "cases.json"))
    ap.add_argument("--only", default="")
    ap.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args()

    cases = json.load(open(a.cases, encoding="utf-8"))
    if a.only:
        keep = set(a.only.split(","))
        cases = [c for c in cases if c["id"] in keep]
    stamp = dt.datetime.now().strftime("%Y-%m-%d_%H%M")
    outdir = os.path.join(ROOT, "agent-output", "test-runs", stamp)
    os.makedirs(outdir, exist_ok=True)
    print(f"Running {len(cases)} case(s), {a.jobs} at a time -> {outdir}")

    results = []
    with cf.ThreadPoolExecutor(max_workers=a.jobs) as ex:
        futs = [ex.submit(run_case, c, a.claude, outdir) for c in cases]
        for fu in cf.as_completed(futs):
            cid, fails, took = fu.result()
            results.append((cid, fails, took))
            print(f"{'PASS' if not fails else 'FAIL'}  {cid}  ({took:.0f}s)")
            for x in fails:
                print(f"      {x}")

    order = {c["id"]: i for i, c in enumerate(cases)}
    results.sort(key=lambda r: order[r[0]])
    passed = sum(1 for r in results if not r[1])
    with open(os.path.join(outdir, "summary.md"), "w", encoding="utf-8") as f:
        f.write(f"# Agent test run {stamp}\n\n**{passed}/{len(results)} passed**\n\n| Case | Result | Time | Problems |\n|---|---|---:|---|\n")
        for cid, fails, took in results:
            f.write(f"| {cid} | {'PASS' if not fails else 'FAIL'} | {took:.0f}s | {'; '.join(fails)} |\n")
    print(f"\n{passed}/{len(results)} passed. Details: {outdir}")


if __name__ == "__main__":
    main()
