#!/usr/bin/env python3
"""Print the sub-agent prompt for a work unit:  scripts/unit_prompt.py <unit number>"""
import json, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent
u = next(x for x in json.load(open(R / "data/queue.json")) if x["unit"] == int(sys.argv[1]))
lines = []
def fname(it): return f"{it['id']}.part{it['part']}.json" if it["pages"] else f"{it['id']}.json"
for it in u["issues"]:
    if (R / "data/articles" / fname(it)).exists():
        continue
    if it["pages"]:
        lines.append(f"- issue `{it['id']}`, PDF pages {it['pages'][0]}–{it['pages'][1]} only "
                     f"→ write data/articles/{it['id']}.part{it['part']}.json with \"pages\": {it['pages']}")
    else:
        lines.append(f"- issue `{it['id']}`, all pages → write data/articles/{it['id']}.json")
print(f"""Read /home/tf5nn/Work/cqtf-index/AGENT_BRIEF.md carefully and follow it exactly (project root /home/tf5nn/Work/cqtf-index).
Your work unit {u['unit']}:
""" + "\n".join(lines) + """
Process the issues one at a time, in this order, and validate each file before moving on. If you run short on room, finish and validate the current file and say in your report which issues are not done. Report briefly (files written, number of articles, number of `review` points).""")
