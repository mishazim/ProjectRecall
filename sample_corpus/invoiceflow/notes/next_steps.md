# InvoiceFlow — next steps

Invented sample notes for the public demo and eval.

## Overview

Invoicing for a one-person freelance business: clients, time entries, PDF invoices and
payment tracking. Django with PostgreSQL.

## Payments

Stripe Checkout handles card payments. The webhook marks an invoice paid; it is idempotent
on the event ID because Stripe retries deliveries. Fees average 2.9%, so bank transfer stays
the default option on the invoice.

## Reports

The quarterly income report took 48 seconds because it loaded every time entry into Python.
Moving the sum into one SQL query with GROUP BY brought it to 0.9 seconds.

## PDF generation

WeasyPrint renders the invoice from an HTML template. Fonts are embedded because one
client's viewer replaced the missing font with a serif.

## Reminders

A reminder email goes out 7 days after the due date and again at 21 days. Reminders are sent
at 09:00 in the client's time zone.

## Numbering

Invoice numbers are sequential per year, like 2031-0042. The tax office does not allow gaps,
so a number is assigned only when the invoice is finalized, inside a transaction.

## Known problems

- Time entries that cross midnight are counted on the start date only.
- Currency conversion uses the rate on the invoice date, not the payment date.
