---
name: archive
description: List, extract and create zip/tar archives inside the working directory.
---
- Always `archive_list` before extracting to check size and paths.
- Extraction refuses members that would land outside the destination folder (path traversal).
- `archive_create` picks the format from the extension: .zip, .tar, .tar.gz/.tgz.
