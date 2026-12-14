import re

import httpx

from art_seed.errors import ToolError
from art_seed.tools.base import Tool, ToolContext, params
from art_seed.tools.policy import resolve_in_workdir

TAG_RX = re.compile(r"<script.*?</script>|<style.*?</style>|<[^>]+>", re.S | re.I)


def _get(url: str) -> httpx.Response:
    if not url.startswith(("http://", "https://")):
        raise ToolError("Only http(s) URLs are supported")
    try:
        resp = httpx.get(url, timeout=30, follow_redirects=True)
    except (httpx.HTTPError, httpx.InvalidURL) as exc:
        raise ToolError(f"Request failed: {exc}") from None
    return resp


def http_get(ctx: ToolContext, url: str, max_chars: int = 6000) -> str:
    resp = _get(url)
    text = resp.text
    if "html" in resp.headers.get("content-type", ""):
        text = re.sub(r"\s+", " ", TAG_RX.sub(" ", text))
    return f"HTTP {resp.status_code}\n{text[:max_chars]}"


def http_download(ctx: ToolContext, url: str, dest: str) -> str:
    resp = _get(url)
    resolve_in_workdir(ctx.workdir, dest).write_bytes(resp.content)
    return f"HTTP {resp.status_code}, saved {len(resp.content)} bytes to {dest}"


TOOLS = [
    Tool(
        "http_get",
        "GET a URL and return status plus body as text (HTML stripped), truncated to max_chars.",
        params(["url"], url={"type": "string"}, max_chars={"type": "integer"}),
        http_get,
    ),
    Tool(
        "http_download",
        "GET a URL and save the raw response body to a file in the working directory.",
        params(["url", "dest"], url={"type": "string"}, dest={"type": "string"}),
        http_download,
    ),
]
