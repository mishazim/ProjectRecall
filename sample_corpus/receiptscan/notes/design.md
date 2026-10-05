# ReceiptScan — design notes

Invented sample notes for the public demo and eval.

## What it does

Photographs paper receipts, reads the total, date and merchant, and exports a spreadsheet
for tax time.

## OCR

Tesseract was the first engine and misread about one total in six on thermal paper.
PaddleOCR cut the error rate on totals to 3%. Receipts are deskewed and converted to
greyscale first.

## Parsing

The total is the largest amount that appears after the word "total" or "amount due". Dates
are parsed with a list of 14 formats; an ambiguous day-month order is resolved by the
store's country.

## Storage

One SQLite database, with the images kept as files beside it and named by SHA-256. Storing
images as blobs made the database 9 GB and backups slow.

## Duplicate detection

The same receipt photographed twice is caught by a perceptual hash with a Hamming distance
below 6.

## Export

A yearly CSV with one row per receipt, plus a ZIP of the images. The accountant asked for
totals grouped by tax category, so there are 11 fixed categories.

## Rejected ideas

- Email receipt import: rejected because parsing every shop's HTML is endless work.
- Bank linking: a different problem, already covered by another tool.
