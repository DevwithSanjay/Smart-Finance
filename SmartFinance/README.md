# SmartFinance
Local personal finance management website built with Flask, SQLite, HTML, CSS and JavaScript.

## Run
```bash
python -m pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000

## Test
```bash
pytest -q
```

## Features
- Registration/login with password hashing and JWT expiry
- User-owned income/expense transactions
- Categories and weekly/monthly budgets
- Financial totals, spending-by-category analytics and CSV export
- SQLite persistence and automated tests

## Scope notes
This is a local prototype. It does not connect to banks, process payments, provide investment/tax advice, use external financial APIs, or deploy to cloud hosting. Recurring transactions and date-filtered reports are not implemented in this starter and should be treated as future enhancements unless added and tested.
Never use real financial credentials or sensitive personal financial records in a demo.
