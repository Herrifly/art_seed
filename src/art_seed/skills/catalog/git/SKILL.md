---
name: git
description: Inspect and record changes in a git repository (status, diff, log, add, commit).
---
Use these tools instead of raw `git` in bash: their output is trimmed for the context window.

- Start with `git_status` to see what changed, then `git_diff` for details. Diff one path at a time on big changes.
- Stage explicitly with `git_add` (list of paths). Never stage `.art_seed/`, virtualenvs or build output.
- `git_commit` message: imperative subject up to 72 chars, blank line, short body explaining why.
- Pushing is blocked by the harness policy. Do not try to work around it.
