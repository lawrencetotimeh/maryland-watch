#!/usr/bin/env python3
"""Safety check. Run before every public build. Exits 1 on any problem.

  python3 tools/check.py
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FORBIDDEN_KEYS = {"notes_private", "priority", "proof", "flag", "cluster", "news", "mission", "closer_kit"}
BANNED = re.compile(r"\b(corrupt\w*|criminal|fraud\w*|stole|stolen|theft|bought|vault|notes_private|INTERNAL)\b", re.I)
ALLOWED_PHRASES = ["call anyone corrupt or criminal unless"]  # Lawrence approves exceptions here, one exact phrase per entry.
LABELS = {"verified", "news", "our-math", "our-finding"}
problems = []


def walk_keys(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in FORBIDDEN_KEYS:
                problems.append(f"{path}: private field '{k}'")
            walk_keys(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            walk_keys(v, f"{path}[{i}]")


def words(text, where):
    for m in BANNED.finditer(text):
        ctx = text[max(0, m.start() - 40): m.end() + 40].replace("\n", " ")
        if not any(a in ctx for a in ALLOWED_PHRASES):
            problems.append(f"{where}: word '{m.group(0)}' needs Lawrence's OK: ...{ctx}...")


for p in ROOT.rglob("*"):
    rel = p.relative_to(ROOT).as_posix()
    if rel.startswith((".git/", "preview")):
        continue
    if "draft" in p.name.lower() and p.suffix != ".py":
        problems.append(f"{rel}: drafts must never be in this repo")

content = ROOT / "content"
for f in sorted((content / "missions").glob("*.json")) if (content / "missions").exists() else []:
    m = json.loads(f.read_text())
    rel = f.relative_to(ROOT).as_posix()
    if m.get("public") is not True:
        problems.append(f"{rel}: public is not true")
    walk_keys(m, rel)
    if m.get("dollars_label") not in LABELS:
        problems.append(f"{rel}: dollar figure has no label")
    for s in m.get("sources", []):
        if s.get("label") not in LABELS:
            problems.append(f"{rel}: source '{s.get('title')}' has no label")
        if not s.get("url") and not s.get("saved_copy") and not (s.get("label") == "our-math" and s.get("note")):  # Lawrence OK Dec 13, 2026: our math passes when the note shows the arithmetic
            problems.append(f"{rel}: source '{s.get('title')}' has no official link or saved copy")
    for e in m.get("timeline", []):
        if e.get("label") not in LABELS or not e.get("source"):
            problems.append(f"{rel}: timeline entry {e.get('date')} lacks a label or source")
    for a in (m.get("impact") or {}).get("at_stake", []):
        if a.get("label") not in LABELS:
            problems.append(f"{rel}: at-stake amount {a.get('amount')} has no label")
    letters = json.dumps(m.get("requests", [])) + (m.get("follow_up") or "")
    words(json.dumps({k: v for k, v in m.items() if k not in ("requests", "follow_up")}), rel)

for p in (content / "pages").glob("*.md") if (content / "pages").exists() else []:
    words(p.read_text(), p.relative_to(ROOT).as_posix())

docs = content / "documents"
for p in docs.glob("*") if docs.exists() else []:
    if p.stat().st_size > 25_000_000:
        problems.append(f"{p.name}: over 25 MB, host it on R2 instead")

if problems:
    print("CHECK FAILED. Nothing should be published until these are fixed:")
    for x in problems:
        print(" -", x)
    sys.exit(1)
print("Check passed.")
