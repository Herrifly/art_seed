import shutil
import socket

from art_seed.skills.helpers import sh
from art_seed.tools.base import Tool, ToolContext, params
from art_seed.tools.policy import resolve_in_workdir


def list_processes(ctx: ToolContext, name_filter: str = "") -> str:
    out = sh(ctx, "ps", "-eo", "pid,ppid,pcpu,pmem,etime,args", "--sort=-pcpu")
    lines = out.splitlines()
    keep = [lines[0], lines[1]] + [ln for ln in lines[2:] if name_filter in ln]
    return "\n".join(keep[:60])


def port_check(ctx: ToolContext, port: int, host: str = "127.0.0.1") -> str:
    with socket.socket() as s:
        s.settimeout(1)
        busy = s.connect_ex((host, port)) == 0
    return f"{host}:{port} is {'in use' if busy else 'free'}"


def disk_usage(ctx: ToolContext, path: str = ".") -> str:
    total, used, free = shutil.disk_usage(resolve_in_workdir(ctx.workdir, path))
    gb = 1024**3
    return f"total={total / gb:.1f}G used={used / gb:.1f}G free={free / gb:.1f}G"


TOOLS = [
    Tool(
        "list_processes",
        "List running processes sorted by CPU, optionally filtered by a substring.",
        params(name_filter={"type": "string"}),
        list_processes,
    ),
    Tool(
        "port_check",
        "Check whether a TCP port accepts connections on a host (default localhost).",
        params(["port"], port={"type": "integer"}, host={"type": "string"}),
        port_check,
    ),
    Tool(
        "disk_usage",
        "Show total, used and free disk space for the filesystem holding a path.",
        params(path={"type": "string"}),
        disk_usage,
    ),
]
