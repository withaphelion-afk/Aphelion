"""Learning loop: pull YouTube stats → Claude rewrites playbook/playbook.md → next scripts & rankings use it.

  python -m pipeline.learn
"""
import json
from pathlib import Path
from . import aphelion, llm

ROOT = Path(__file__).resolve().parent.parent
PB = ROOT / "playbook" / "playbook.md"


def main():
    try:
        print("stats:", aphelion.post("/api/studio/metrics/refresh"))
    except RuntimeError as e:
        print("stats refresh skipped:", e)
    items = aphelion.get("/api/studio/performance")["items"]
    if len(items) < 3:
        print(f"only {len(items)} finished videos — need 3+ before learning anything useful"); return
    current = PB.read_text() if PB.exists() else "(empty)"
    new = llm.ask(llm.render_prompt("learn", playbook=current, data=items))
    PB.parent.mkdir(exist_ok=True)
    PB.write_text(new.strip() + "\n")
    print(f"✔ playbook updated ({len(new.splitlines())} lines) → {PB}")


if __name__ == "__main__":
    main()
