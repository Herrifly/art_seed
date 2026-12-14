---
name: python_dev
description: Run pytest and ruff, execute Python snippets; use for any Python test/lint/debug loop.
---
Workflow for Python changes:

1. Run `run_pytest` with `quiet=true` first. It prints only the failure summary, which is usually enough.
2. Re-run a single failing test with `k` (a -k expression) and `quiet=false` to get the full traceback.
3. Fix the code, then re-run the narrow test, then the whole suite once at the end.
4. `ruff_check` reports lint errors; `ruff_format` rewrites files in place, so run it only on files you changed.
5. `python_run` executes a short snippet in the working directory (import the project and poke at objects)
   and is faster than writing a scratch file.

The tools use `python -m pytest` and `python -m ruff` from the current environment. If a module is missing,
say so in the final answer rather than installing packages globally.
