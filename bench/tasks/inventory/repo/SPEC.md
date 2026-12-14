# CLI specification

## report

`python -m inventory.cli [--data PATH] report` prints `category: value` lines sorted by category, then
`TOTAL: value`. Values have two decimals.

## low-stock

`python -m inventory.cli [--data PATH] low-stock [--threshold N]`

- Lists items whose quantity is strictly below N. Default N is 5.
- One item per line, formatted as `SKU,qty`.
- Sorted by quantity ascending, ties broken by SKU ascending.
- If nothing matches, prints exactly `No low-stock items.`
- Exit code 0 in both cases.
