import json
import pytest

from overdue import main

HEADER = "loan_id,item_id,borrower,due,returned"


@pytest.fixture
def create_csv(tmp_path):
    def make(rows):
        path = tmp_path / "loans.csv"

        path.write_text(HEADER + "".join(rows))

        return str(path)
    return make

def overdue_loan(create_csv, capsys):
    csv_file = create_csv([
        "L-1001,CAM-01,alice,2026-12-01,\n"
        "L-1002,LAP-01,bala,2026-12-05,"
        "L-1003,TRI-01,chen,2026-11-01,2026-11-02\n"
        "L-1004,VR-01,dinesh,2026-12-20,"
    ])

    exit_code = main([csv_file, "--today", "2026-12-08"])

    out, err = capsys.readouterr()

    assert exit_code == 0
    assert err == ""

    data = json.loads(out)

    assert data["today"] == "2026-12-08"
    assert data["count"] == 2
    assert data ["overdue"] == [
        {
            "loan_id": "L-1001",
            "borrower": "alice",
            "item_id": "CAM-01",
            "days_overdue": 7,
        },
        {
            "loan_id": "L-1002",
            "borrower": "bala",
            "item_id": "LAP-01",
            "days_overdue": 3,
        }
    ]
    

def bad_row(create_csv, capsys):
    csv_file = create_csv([
        "L-1001,CAM-01,alice,2026-12-01,\n"
        "L-1002,LAP-01,2026-12-05,"
        "L-1004,VR-01,dinesh,not-a-date,"
    ])


    exit_code = main([csv_file, "--today", "2026-12-08"])

    out, err = capsys.readouterr()

    assert exit_code == 2
    assert "line 3:" in err
    assert "line 4:" in err

    data = json.loads(out)

    assert data["count"] == 1
    assert data ["overdue"][0]["loan_id"] == "L-1001"

