---
name: data
description: Query structured data files: JSON paths, TOML keys, CSV summaries, SQLite queries.
---
- `json_get` takes a dotted path with integer indexes, e.g. `items.0.price`. Empty path returns the top-level keys.
- `toml_get` works the same way for TOML files such as pyproject.toml.
- `csv_summary` prints the header, row count, and a few sample rows; read the whole file only if it is small.
- `sqlite_query` runs read-only SQL (the database is opened in read-only mode). Add LIMIT to big queries.
