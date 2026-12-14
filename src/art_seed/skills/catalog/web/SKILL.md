---
name: web
description: Fetch documents over HTTP(S): read a page as text or download a file into the working directory.
---
- `http_get` returns at most `max_chars` of the body; HTML tags are stripped to plain text.
- `http_download` saves the raw body to a file. Use it for archives and data files, then inspect locally.
- Do not send secrets or project data in URLs.
