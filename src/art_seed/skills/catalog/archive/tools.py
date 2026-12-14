import functools
import tarfile
import zipfile
from pathlib import Path

from art_seed.errors import ToolError
from art_seed.tools.base import Tool, ToolContext, params
from art_seed.tools.policy import resolve_in_workdir


def _archive_errors(fn):
    """A broken or hostile archive is the model's problem to solve, not a harness bug."""

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except (zipfile.BadZipFile, tarfile.TarError) as exc:
            raise ToolError(f"Bad archive: {exc}") from None

    return wrapper


@_archive_errors
def archive_list(ctx: ToolContext, path: str) -> str:
    target = resolve_in_workdir(ctx.workdir, path)
    if zipfile.is_zipfile(target):
        with zipfile.ZipFile(target) as zf:
            items = [f"{i.file_size:>10}  {i.filename}" for i in zf.infolist()]
    elif tarfile.is_tarfile(target):
        with tarfile.open(target) as tf:
            items = [f"{m.size:>10}  {m.name}" for m in tf.getmembers()]
    else:
        raise ToolError(f"{path} is not a zip or tar archive")
    return "\n".join(items[:300]) + (f"\n... {len(items) - 300} more" if len(items) > 300 else "")


@_archive_errors
def archive_extract(ctx: ToolContext, path: str, dest: str) -> str:
    target, out = resolve_in_workdir(ctx.workdir, path), resolve_in_workdir(ctx.workdir, dest)
    out.mkdir(parents=True, exist_ok=True)
    if zipfile.is_zipfile(target):
        with zipfile.ZipFile(target) as zf:
            for name in zf.namelist():
                resolve_in_workdir(out, name)
            zf.extractall(out)
    elif tarfile.is_tarfile(target):
        with tarfile.open(target) as tf:
            tf.extractall(out, filter="data")
    else:
        raise ToolError(f"{path} is not a zip or tar archive")
    return f"Extracted {path} to {dest}"


def archive_create(ctx: ToolContext, dest: str, paths: list[str]) -> str:
    out = resolve_in_workdir(ctx.workdir, dest)
    sources = [resolve_in_workdir(ctx.workdir, p) for p in paths]
    if dest.endswith(".zip"):
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
            for src in sources:
                for f in [src] if src.is_file() else sorted(src.rglob("*")):
                    zf.write(f, Path(f).relative_to(ctx.workdir.resolve()))
    elif dest.endswith((".tar", ".tar.gz", ".tgz")):
        with tarfile.open(out, "w:gz" if dest.endswith(("gz", "tgz")) else "w") as tf:
            for src in sources:
                tf.add(src, src.relative_to(ctx.workdir.resolve()))
    else:
        raise ToolError("dest must end with .zip, .tar, .tar.gz or .tgz")
    return f"Created {dest} ({out.stat().st_size} bytes)"


TOOLS = [
    Tool(
        "archive_list",
        "List members of a zip or tar archive with their uncompressed sizes.",
        params(["path"], path={"type": "string"}),
        archive_list,
    ),
    Tool(
        "archive_extract",
        "Extract a zip or tar archive into a destination folder inside the working "
        "directory. Members escaping the destination are rejected.",
        params(["path", "dest"], path={"type": "string"}, dest={"type": "string"}),
        archive_extract,
    ),
    Tool(
        "archive_create",
        "Create a .zip, .tar or .tar.gz archive from files and folders.",
        params(["dest", "paths"], dest={"type": "string"}, paths={"type": "array", "items": {"type": "string"}}),
        archive_create,
    ),
]
