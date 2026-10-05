# BudgetBot — design notes

Invented sample notes for the public demo and eval.

## What it does

Imports bank CSV exports, categorizes each transaction, and produces a monthly spending report.

## Categorization

The first version used keyword rules and got 74% of transactions right. The current version
uses a gradient-boosted tree on merchant-name character n-grams plus the amount, and reaches
93% on a 2,000-row hand-labeled set. Anything below 0.6 confidence goes to a review queue
instead of being auto-filed.

## Storage

SQLite, one file per year. A single database grew slow once the transactions table passed
about 400,000 rows because the report queries were missing an index on `(account_id, posted_date)`.
Adding that index took the monthly report from 11 seconds to 0.4 seconds, so the per-year
split is now only for easier backups.

## Duplicate detection

Banks re-export pending transactions with a different ID once they post. Duplicates are matched
on amount, account and a date window of three days, then merged, keeping the posted record.

## Rejected ideas

- Plaid integration: rejected because of the monthly fee and because CSV export is enough.
- A mobile app: the report is a static HTML page opened from a home-screen shortcut instead.
