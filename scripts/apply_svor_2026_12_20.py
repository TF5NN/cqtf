#!/usr/bin/env python3
"""One-off: record the answers of 2026-12-20 (data/svor/2026-12-20-utvarpstidindi.txt).

Source: Útvarpstíðindi 1946–1947 on Tímarit.is, a printed primary source read from the page scans
(~/Work/utvarpstidindi-ira). Not AI research and not an answer from ÍRA.

- V-487 (open): set to leyst with svar + svar_frá.
- V-014, V-179, V-181, V-370 (already answered by AI research): the confirmation is appended to "svar"
  in brackets and "staðfest_frumheimild" is set; svar_frá is left as it was.
Dry run unless --write.
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REG = ROOT / "data/review.json"
SVOR = ROOT / "data/svor/2026-12-20-utvarpstidindi.txt"
DATE = "2026-12-20"
FROM = "Frumheimild: Útvarpstíðindi 1946–1947 (Tímarit.is), lesið af Claude 20.12.2026"
OPEN, CONFIRM = {"V-487"}, {"V-014", "V-179", "V-181", "V-370"}

ans = dict(re.findall(r"^(V-\d{3})(?: \(opið\))?: (.+)$", SVOR.read_text(), re.M))
assert set(ans) == OPEN | CONFIRM, sorted(ans)

reg = json.loads(REG.read_text())
items = {v["id"]: v for v in reg["items"].values()}
for i in sorted(OPEN | CONFIRM):
    v = items[i]
    if i in OPEN:
        assert v["status"] == "opið", (i, v["status"])
        v.update(status="leyst", svar=ans[i], svarað=DATE, svar_frá=FROM)
    else:
        assert v["status"] == "leyst" and v["svar"], i
        if "[Frumheimild" in v["svar"]:
            sys.exit(f"STOP {i}: already has a primary-source note")
        v["svar"] = v["svar"].rstrip() + f" [Frumheimild, Útvarpstíðindi: {ans[i]}]"
        v["staðfest_frumheimild"] = DATE
    print(f"{i}: {v['status']} · {v['svar'][-160:]}")

if "--write" in sys.argv:
    REG.write_text(json.dumps(reg, ensure_ascii=False, indent=1))
    print("written", REG)
else:
    print("dry run (add --write)")
