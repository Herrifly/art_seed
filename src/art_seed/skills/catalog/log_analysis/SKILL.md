---
name: log_analysis
description: Analyse large log files without reading them whole (level stats, search, first occurrence, line window).
---
Never `cat` a big log: it fills the context window and gets truncated anyway. Instead:

1. `log_stats` gives line count, counts per level and the most frequent normalized messages. Start here.
2. `log_first` finds the first line matching a pattern. Root causes are usually before the error storm,
   so look for the earliest anomaly, not the most frequent one.
3. `log_window` shows lines around a line number to read the context of an event.
4. `log_search` lists matching lines (capped) when you need several occurrences, e.g. all lines of one request id.

Correlate by ids (request id, trace id, sku, user) found in the window around the first anomaly.
