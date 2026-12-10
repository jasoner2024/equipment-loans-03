import argparse
import csv
import json
import sys
from datetime import date, datetime


def parse_date(value):
    return datetime.strptime(value.strip(), "%Y-%m-%d").date()

def main(argv=None):
    parser = argparse.ArgumentParser(description="Report overdue loans")

    parser.add_argument("csv_file", help="CSV with loan_id,item_id,borrower,due,returned")
    parser.add_argument("--today", type=parse_date, default=date.today(),
                        help="Date to compare against in YYYY-MM-DD (default: today)")

    args = parser.parse_args(argv)
    overdue = []
    bad_rows = 0

    with open(args.csv_file, newline="") as f:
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