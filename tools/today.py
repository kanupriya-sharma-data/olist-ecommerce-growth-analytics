"""Print today's row of docs/DAILY_GUIDE.md as a checklist.

    python tools/today.py                    today; also saves docs/TODAY.md
    python tools/today.py --date 2027-01-04  preview another day (saves nothing)
"""
import argparse
import re
from datetime import date, timedelta
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / "docs"
START = date(2026, 12, 27)  # day01
MONTHS = {"Dec": (2026, 12), "Jan": (2027, 1), "Feb": (2027, 2)}

# Build tasks containing work Kanupriya must learn, so Claude may not write it.
LEARN = re.compile(r"\bquery\b|port star schema|yourself|your own|your words|\bDAX\b|findings(?! placeholder)|memo", re.I)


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


def checklist(day, rows):
    title = f"# {day:%a} {day.day} {day:%b %Y}"
    row = next((r for r in rows if r[0] <= day <= r[1]), None)
    if row is None:
        later = [r for r in rows if r[0] > day]
        lines = [title, "", "No row in DAILY_GUIDE.md for this date. Use it to rest or catch up."]
        if later:
            lines.append(f"Next row starts {later[0][0]:%a} {later[0][0].day} {later[0][0]:%b}: {later[0][2]}")
        return "\n".join(lines)

    first, last, task, done = row
    number = (day - START).days + 1
    part = todays_part(task, first, last, day)
    if last > first:
        title += f" (day {(day - first).days + 1} of {(last - first).days + 1} for this row)"
    if LEARN.search(task):
        build_rule = "NO for the SQL, stats or findings: you write them. Setup help, errors after 15 minutes and review are fine."
    else:
        build_rule = "YES, for setup, boilerplate, errors after 15 minutes and review."
    topic = part or "today's task"
    steps = [
        ("Watch", "Not listed in DAILY_GUIDE.md. Check your v4 plan.", "NO, you watch it."),
        ("Write from memory", f"No notes: write the main code, SQL or steps for {topic}.", "NO. Afterwards it may review what you wrote."),
        ("Build task", task + (f"\n   Today's part: {part}" if part else ""), build_rule),
        ("Explain aloud", f"Explain {topic} in 2 minutes, without notes.", "YES, only to quiz you."),
        ("Commit", f'Message: "day{number:02d}: <what you did>"', "YES, for help with Git commands."),
        ("Tick tracker", "Tick only if the 'Done when' line is true.", "NO, you tick it."),
    ]
    lines = [title, "", f"Done when: {done}", ""]
    for i, (name, what, allowed) in enumerate(steps, 1):
        lines += [f"{i}. [ ] {name}: {what}", f"   Claude allowed? {allowed}", ""]
    return "\n".join(lines).rstrip()


def main():
    parser = argparse.ArgumentParser(description="Show today's checklist")
    parser.add_argument("--date", type=date.fromisoformat, help="preview another day, e.g. 2027-01-04")
    args = parser.parse_args()
    text = checklist(args.date or date.today(), read_guide((DOCS / "DAILY_GUIDE.md").read_text(encoding="utf-8")))
    print(text)
    if args.date is None:
        (DOCS / "TODAY.md").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
