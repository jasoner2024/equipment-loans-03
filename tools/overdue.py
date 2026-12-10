import csv
import argparse
import sys
import json
from datetime import date, datetime
# 1. Take the CSV file as its argument, and an option --today (a date such as 2026-12-08; default: today's date).
def parse_date(value):
    return datetime.strptime(value.strip(), "%Y-%m-%d").date()

def main(argv=None):
    parser = argparse.ArgumentParser(description="Report overdue loans")

    parser.add_argument("csv_file", help="CSV with loan_id,item_id,borrower,due,returned")
    parser.add_argument("--today", type=parse_date, default=date.today(),help="Date to compare against in YYYY-MM-DD (default: today)")

    args = parser.parse_args(argv)
    overdue = []
    bad_rows = 0

    with open(args.csv_file, newline="") as f:
        # 2. Print JSON to standard output: {"today": "2026-12-08", "count": <number>, "overdue": [...]}.
        # Each entry has loan_id, borrower, item_id and days_overdue (today minus the due date, in days). 
        # A loan is overdue when it has no returned date and its due date is before --today.
        reader = csv.DictReader(f)
        for row in reader:
            line = reader.line_num

            # 4. For a row with an empty borrower, or a due date that is not a valid date: 
            borrower = (row.get("borrower") or "").strip()

            if not borrower:
                print(f"line {line} empty borrower", file=sys.stderr)
                bad_rows += 1
                continue

            due = (row.get("due") or "").strip()

            try:
                due = parse_date(due)
            except ValueError:
                print(f"line {line} invalid due date ${due}", file=sys.stderr)
                bad_rows += 1
                continue

            returned = (row.get("returned") or "").strip()

            if not returned and due < args.today:
                overdue.append({
                    "loan_id": row["loan_id"].strip(),
                    "borrower": borrower,
                    "item_id": row["item_id"].strip(),
                    "days_overdue": (args.today - due).days,
                })
        
        # 3. Sort the entries by days_overdue, largest first.
        overdue.sort(key=lambda entry: entry["days_overdue"], reverse=True)

        # print "line <n>: <reason>" to standard error (the header is line 1), skip the row, and end with exit code 2. With no bad row, end with exit code 0.
        print(
            json.dumps(
                {
                    "today": args.today.isoformat(),
                    "count": len(overdue),
                    "overdue": overdue,
                },
                indent=2
            )
        )

        return 2 if bad_rows else 0


if __name__ == "__main__":
    sys.exit(main())