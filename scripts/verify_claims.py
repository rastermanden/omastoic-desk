#!/usr/bin/env python3
"""
3-Step Product-to-Sales Truth Gate verifier for OmaStoic Desk.
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "docs" / "verification" / "claims-manifest.json"
WAITLIST_JS = ROOT / "functions" / "api" / "waitlist.js"
INDEX_HTML = ROOT / "site" / "index.html"
SETUP_HTML = ROOT / "site" / "setup" / "index.html"

errors = []
data = json.loads(MANIFEST.read_text(encoding="utf-8"))

if data.get("paid_checkout_enabled") is not False:
    errors.append("claims-manifest.json: paid_checkout_enabled must be false before physical sign-off")

waitlist_txt = WAITLIST_JS.read_text(encoding="utf-8")
if "PAID_CHECKOUT_ENABLED = false" not in waitlist_txt:
    errors.append("functions/api/waitlist.js: PAID_CHECKOUT_ENABLED must be locked to false")

checklist = ROOT / data.get("physical_test_checklist", "")
if not checklist.is_file():
    errors.append(f"missing physical test checklist: {checklist}")

index_txt = INDEX_HTML.read_text(encoding="utf-8")
if "product visualization" not in index_txt.lower() or "pre-prototype" not in index_txt.lower():
    errors.append("site/index.html missing honest pre-prototype visualization disclosure")

setup_txt = SETUP_HTML.read_text(encoding="utf-8")
FORBIDDEN_ON_SETUP = [r"\bDIY\b", r"\bGitHub\b", r"\bKiCad\b", r"\bESP32\b", r"\bSSD1677\b", r"\bBQ25180\b", r"\bRV-3028\b"]
for pat in FORBIDDEN_ON_SETUP:
    if re.search(pat, setup_txt, re.I):
        errors.append(f"site/setup/index.html must stay consumer-friendly (found forbidden jargon matching {pat})")

for html_path in (INDEX_HTML, SETUP_HTML):
    txt = html_path.read_text(encoding="utf-8")
    for m in re.finditer(r'(?:src|href)="(/assets/[^"]+)"', txt):
        asset = ROOT / "site" / m.group(1).lstrip("/")
        if not asset.is_file():
            errors.append(f"{html_path.relative_to(ROOT)} references missing asset: {m.group(1)}")

claims = data.get("claims", [])
if not claims:
    errors.append("claims-manifest.json has no claims")

for c in claims:
    cid = c.get("id", "<unknown>")
    for ev in c.get("evidence", []):
        p = ROOT / ev["file"]
        if not p.is_file():
            errors.append(f"claim '{cid}' missing evidence file: {ev['file']}")
            continue
        needle = ev.get("match", "")
        if needle:
            content = p.read_text(encoding="utf-8", errors="ignore")
            if needle not in content:
                errors.append(f"claim '{cid}' evidence mismatch: '{needle}' not found in {ev['file']}")

if errors:
    print("\n".join(errors))
    sys.exit(1)

print(f"truth-gate OK: {len(claims)} claims traced 1:1 to BOM/CAD/firmware/site, paid_checkout_enabled=false, pre-prototype labeled, /setup jargon-free")
