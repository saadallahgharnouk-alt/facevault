# FaceVault attendance

Extract the folder and use Python 3.11 or later in an isolated environment. Install with `python -m pip install -r requirements.txt`. No network access is needed for analysis. Both scripts run independently.

Try “Analyze December 2026, flag incomplete entries and summarize each department in Excel.”

```sh
python scripts/attendance.py examples/december.csv --start 2026-12-01 --end 2026-12-31 --output december.xlsx --output december.csv --output december.json
```

Expect 11 scanned rows, one outside December and six retained employee days. Four complete pairs total 32.25 hours. Operations has four days and 16.50 hours, Design has two days and 15.75 hours. Rows 4 and 8 each lack one punch. Row 7 repeats a record, 9 has reversed times and 10–11 conflict. Ask the record owner to verify those rows. See [counting rules](references/schema.md).

For “What does the handbook say about vacation?” run `python scripts/policies.py /approved/policies "vacation"`. Return only supporting quotes. Search matches words, so try precise topic terms if needed.

Run tests with pytest installed using `python -m pytest -o pythonpath=scripts tests` from this directory. Use synthetic data for demonstrations.
