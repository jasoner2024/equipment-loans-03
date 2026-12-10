# Equipment loan API

A small Python (Flask) service for lending lab equipment (cameras, laptops and more) to students.

## Run it on your laptop

You need Git and Docker or Podman. You do not need Python or Terraform on your laptop.
On Windows, use Git Bash for these commands.

| Command | What it does |
|---------|--------------|
| `bash dev.sh check` | Check your set-up, then build, test and lint |
| `bash dev.sh test` | Run the unit tests in `tests/` |
| `bash dev.sh test tools` | Run the unit tests in `tools/` |
| `bash dev.sh lint` | Run the linter and the format check |
| `bash dev.sh python tools/x.py` | Run a Python script |
| `bash dev.sh tf terraform/q1-3 apply -auto-approve` | Run Terraform in a folder |
| `bash dev.sh run` / `bash dev.sh stop` | Start / stop the API on http://localhost:8080 |
| `bash dev.sh help` | All commands |

Everything runs in a container. Files that `bash dev.sh python ...` writes in the project are
copied back to your laptop, and so are `.tf` files changed by `bash dev.sh tf <folder> fmt`.

## API

| Method | Path | What it does |
|--------|------|--------------|
| GET | `/health` | `{"status": "UP"}` |
| GET | `/version` | The version in the `APP_VERSION` environment variable (default `dev`) |
| GET | `/items?lab=<lab>` | Items, for one lab or for all |
| GET | `/loans?borrower=<name>` | Loans, for one borrower or for all |
| POST | `/loans` | Borrow an item: `{"item_id", "borrower", "start", "days"}` (1 to 14 days) |
| POST | `/loans/<loan_id>/return` | Return an item: `{"returned"}` |

Example:

```bash
curl -X POST localhost:8080/loans -H "Content-Type: application/json" \
  -d '{"item_id":"CAM-01","borrower":"alice","start":"2026-12-01","days":7}'
```

## Code

- `src/loanbook/`: the service (`app.py` is the web layer, `loans.py` the rules, `items.py` the
  equipment)
- `tests/`: unit tests (`pytest`)
- `data/`: sample data
- `terraform/`: `items.yaml` (the equipment by lab) and small Terraform folders (local providers
  only)
- `Dockerfile`: production image; `Dockerfile.dev`: image used by `dev.sh`

Python commands, if you have Python 3.10 or later and prefer not to use a container:

```bash
pip install -r requirements-dev.txt
pytest -q
ruff check . && ruff format --check .
```
