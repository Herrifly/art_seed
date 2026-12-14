---
name: docs
description: Edit Markdown documentation: show a file's heading outline, insert or replace a section by heading.
---
- Look at `markdown_outline` first to see the structure and exact heading text.
- `upsert_section` replaces the body of an existing section (until the next heading of the same or higher
  level) or appends a new section at the end of the file. Keep the style of the existing document.
