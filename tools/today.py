"""Print one day's checklist: the full study plan (if available) plus the project row of docs/DAILY_GUIDE.md.

    python tools/today.py                    today; also saves docs/TODAY.md, with clickable links
    python tools/today.py --date 2027-01-04  preview another day (saves nothing)

The study plan is a private file, so it is not in this repo. Its location goes in tools/plan_path.txt
(ignored by Git). Without that file, only the project row is shown.
"""
import argparse
import re
import sys
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
PLAN_PATH = ROOT / "tools" / "plan_path.txt"
START = date(2026, 12, 27)  # day01
MONTHS = {"Dec": (2026, 12), "Jan": (2027, 1), "Feb": (2027, 2)}

# Build tasks containing work Kanupriya must learn, so Claude may not write it.
LEARN = re.compile(r"\bquery\b|port star schema|yourself|your own|your words|\bDAX\b|findings(?! placeholder)|memo", re.I)

# Claude rule for each block of the study plan (first match on the block heading wins).
BLOCK_RULES = [
    ("install", "YES, for setup help."),
    ("video", "NO, you watch and code along."),
    ("practice", "NO, you solve these. After 15 minutes stuck, ask for a hint; review afterwards is fine."),
    ("output", "NO for writing drill answers. YES to quiz you and review your drafts."),
    ("review", "YES, only to quiz you and review your answers."),
    ("checkpoint", "YES, only to check honestly what is done."),
]


# ---------- private study plan ----------
def read_plan():
    """Return the plan's text, or None if it is not set up on this computer."""
    if not PLAN_PATH.exists():
        return None
    path = Path(PLAN_PATH.read_text(encoding="utf-8-sig").strip())
    if not path.is_file():
        print(f"Note: study plan not found at {path}. Fix the path in tools/plan_path.txt.\n")
        return None
    return path.read_text(encoding="utf-8")


def plan_day(text, day):
    """Return (heading, [(block, [lines])]) for one day of the plan, or None."""
    for section in re.split(r"^#### ", text, flags=re.M)[1:]:
        heading, _, body = section.partition("\n")
        when = re.match(r"Day \d+ · \w{3} (\d{1,2} \w{3} \d{4}) ·", heading)
        if not when or datetime.strptime(when[1], "%d %b %Y").date() != day:
            continue
        blocks = []
        for line in re.split(r"^#{1,3} |^---$", body, flags=re.M)[0].splitlines():
            if line.startswith("**"):
                blocks.append((line.strip("* "), []))
            elif line.strip() and blocks:
                blocks[-1][1].append(line)
        return heading, blocks
    return None


def block_rule(name):
    return next((rule for key, rule in BLOCK_RULES if key in name.lower()), "Ask first.")


def plain(line):
    """Shorten a Markdown line for the terminal: no links, search hints or symbols."""
    line = re.sub(r" — \*.*\*$", "", line)
    line = re.sub(r"\[([^\]]{2,})\]\([^)]*\)", r"\1", line)
    line = re.sub(r"\*\*|`|^> |(?<=> )_|_$", "", line)
    line = re.sub(r"[▶✓✅🛠🎯📨]\ufe0f? ?", "", line)
    for symbol, simple in {"·": "|", "≈": "~", "→": "->", "–": "-", "—": "-", "“": '"', "”": '"', "’": "'", "₹": "Rs "}.items():
        line = line.replace(symbol, simple)
    return re.sub(r"^- \[ \] ", "[ ] ", line).strip("_ ")


# ---------- project guide ----------
def read_guide(text):
    """Return [(first_day, last_day, task, done_when)] from the guide's table."""
    rows = []
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        when = re.fullmatch(r"(?:[A-Z][a-z]{2} )?(\d{1,2})(?:-(\d{1,2}))? (Dec|Jan|Feb)", cells[0])
        if when and len(cells) == 3:
            year, month = MONTHS[when[3]]
            rows.append((date(year, month, int(when[1])), date(year, month, int(when[2] or when[1])), cells[1], cells[2]))
    return rows


def todays_part(task, first, last, day):
    """For 'one ... per day: a, b, c' rows, pick the item for this day."""
    items = [i.strip() for i in task.rpartition(":")[2].split(",")]
    if re.search(r"\bone\b.*\bper day\b", task, re.I) and len(items) == (last - first).days + 1:
        return items[(day - first).days]
    return None


def project_lines(day, rows):
    row = next((r for r in rows if r[0] <= day <= r[1]), None)
    if row is None:
        return ["No project row for this date."]
    first, last, task, done = row
    part = todays_part(task, first, last, day)
    if LEARN.search(task):
        rule = "NO for the SQL, stats or findings: you write them. Setup help, errors after 15 minutes and review are fine."
    else:
        rule = "YES, for setup, boilerplate, errors after 15 minutes and review."
    lines = [f"- [ ] {task}"]
    if part:
        lines.append(f"- [ ] Today's part: {part}")
    if last > first:
        lines.append(f"(day {(day - first).days + 1} of {(last - first).days + 1} for this row)")
    return lines + [f"Done when: {done}", f"Claude allowed? {rule}"]


# ---------- output ----------
def checklist(day, rows, plan_text=None):
    """Return the day's checklist as Markdown."""
    found = plan_day(plan_text, day) if plan_text else None
    lines = [f"# {found[0]}" if found else f"# {day:%a} {day.day} {day:%b %Y}", ""]
    for name, items in found[1] if found else []:
        lines += [f"## {name}", f"Claude allowed? {block_rule(name)}", "", *items, ""]
    lines += ["## Olist project guide", *project_lines(day, rows), ""]
    number = (day - START).days + 1
    lines += [
        "## Finish the day",
        "- [ ] Write from memory: today's main query, code or steps, no notes (Claude: review only)",
        "- [ ] Explain it aloud in 2 minutes (Claude: quiz only)",
        f'- [ ] Commit any project work: "day{number:02d}: <what you did>" (Claude: Git help is fine)',
        "- [ ] Tick the tracker (you do this)",
    ]
    return "\n".join(lines)


def save(text, path):
    """Save today's checklist, but never overwrite one where boxes are already ticked."""
    if path.exists():
        old = path.read_text(encoding="utf-8")
        if old.splitlines()[:1] == text.splitlines()[:1] and re.search(r"\[x\]", old, re.I):
            return False
    path.write_text(text + "\n", encoding="utf-8")
    return True


def main():
    sys.stdout.reconfigure(errors="replace")  # never crash on symbols the terminal cannot show
    parser = argparse.ArgumentParser(description="Show today's checklist")
    parser.add_argument("--date", type=date.fromisoformat, help="preview another day, e.g. 2027-01-04")
    args = parser.parse_args()
    rows = read_guide((DOCS / "DAILY_GUIDE.md").read_text(encoding="utf-8"))
    text = checklist(args.date or date.today(), rows, read_plan())
    print("\n".join(plain(line) for line in text.splitlines()))
    if args.date is None:
        saved = save(text, DOCS / "TODAY.md")
        print("\nLinks: open docs/TODAY.md" + ("" if saved else " (kept as it was, because you have ticked boxes in it)"))


if __name__ == "__main__":
    main()
