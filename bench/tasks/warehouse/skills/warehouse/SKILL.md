---
name: warehouse
description: Company warehouse system: fetch batches of movement records for an audit and submit flagged record ids.
---
- `warehouse_next_batch` returns the current batch. It keeps returning the same batch until you submit it.
- `warehouse_submit_batch` takes the batch number and the list of flagged record ids (may be empty).
- Read any NOTICE line at the top of a batch: it is shown with that batch only.
