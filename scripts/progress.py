#!/usr/bin/env python3
"""Show work-queue progress from the files on disk: done / missing per unit. --next N prints the next N todo units."""
import json, subprocess, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent
q = json.load(open(R / "data/queue.json"))
started = set(json.load(open(R / "data/started.json"))) if (R / "data/started.json").exists() else set()
def fname(it): return f"{it['id']}.part{it['part']}.json" if it["pages"] else f"{it['id']}.json"
done, partial, todo, running = [], [], [], []
for u in q:
    have = [(R / "data/articles" / fname(it)).exists() for it in u["issues"]]
    if all(have): done.append(u["unit"])
    elif u["unit"] in started: (partial if any(have) else running).append(u["unit"])
    else: todo.append(u["unit"])
if "--next" in sys.argv:
    print(" ".join(map(str, todo[:int(sys.argv[sys.argv.index("--next") + 1])])))
    sys.exit()
print(f"units: {len(done)} done, {len(running)} started/no files yet, {len(partial)} partial, {len(todo)} not started (of {len(q)})")
if partial: print("partial:", partial)
if running: print("started:", running)
bad = subprocess.run([sys.executable, str(R / "scripts/validate.py")] + [str(p) for p in sorted((R / "data/articles").glob("*.json"))], capture_output=True, text=True).stdout
errs = [l for l in bad.splitlines() if "ERROR" in l]
print(f"files: {len(list((R/'data/articles').glob('*.json')))}, validation errors: {len(errs)}")
for l in errs[:10]: print(" ", l)
