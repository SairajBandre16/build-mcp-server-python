"""MCP server that lets an AI assistant read your automation logs (read-only).

Run: LOG_DIR=/path/to/logs python logs_server.py
"""
import logging
import os
import re
from collections import deque
from datetime import datetime
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from mcp.server.mcpserver.exceptions import ResourceNotFoundError, ToolError
from mcp.types import ToolAnnotations

LOG_DIR = Path(os.getenv("LOG_DIR", "logs")).resolve()
MAX_LINES = 500  # never send a whole 2 GB log to the model

# stdout is the protocol channel: everything for humans goes to stderr
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("logs_server")

mcp = MCPServer(
    "automation-logs",
    instructions="Read-only access to the log files of my scheduled Python scripts. "
                 "Call list_logs first, then tail_log or search_logs.",
)
READ_ONLY = ToolAnnotations(read_only_hint=True, open_world_hint=False)


class LogFile(BaseModel):
    name: str
    size_kb: float
    modified: str


class Match(BaseModel):
    file: str
    line_no: int
    text: str


def inside_log_dir(path: Path) -> bool:
    return path.resolve().is_relative_to(LOG_DIR)  # resolve() follows symlinks and ".."


def safe_path(name: str) -> Path:
    """Resolve a log name inside LOG_DIR, refusing anything that escapes it."""
    path = LOG_DIR / name
    if not inside_log_dir(path):
        raise ToolError(f"{name!r} is outside the log folder")
    if not path.is_file():
        raise ToolError(f"No log called {name!r}. Call list_logs to see what exists.")
    return path


@mcp.tool(annotations=READ_ONLY)
def list_logs() -> list[LogFile]:
    """List the log files in the log folder, newest first."""
    if not LOG_DIR.is_dir():
        raise ToolError(f"Log folder {LOG_DIR} does not exist. Check LOG_DIR in the client config.")
    files = sorted((p for p in LOG_DIR.rglob("*.log*") if p.is_file() and inside_log_dir(p)),
                   key=lambda p: p.stat().st_mtime, reverse=True)
    return [
        LogFile(
            name=p.relative_to(LOG_DIR).as_posix(),
            size_kb=round(p.stat().st_size / 1024, 1),
            modified=datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec="seconds"),
        )
        for p in files
    ]


@mcp.tool(annotations=READ_ONLY, structured_output=False)
def tail_log(
    name: Annotated[str, Field(description='File name from list_logs, for example "backup.log"')],
    lines: Annotated[int, Field(ge=1, le=MAX_LINES, description="Lines to return from the end")] = 50,
) -> str:
    """Return the last lines of one log file."""
    path = safe_path(name)
    with path.open(encoding="utf-8", errors="replace") as f:
        return "".join(deque(f, maxlen=lines))


@mcp.tool(annotations=READ_ONLY)
async def search_logs(
    pattern: Annotated[str, Field(description='Case-insensitive Python regex, for example "timeout|refused"')],
    ctx: Context,
    level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] | None = None,
    limit: Annotated[int, Field(ge=1, le=MAX_LINES)] = 50,
) -> list[Match]:
    """Search every log file for a pattern, newest file first. Optionally only lines of one level."""
    try:
        regex = re.compile(pattern, re.IGNORECASE)
    except re.error as exc:
        raise ToolError(f"Invalid regular expression: {exc}") from None

    files = list_logs()
    matches: list[Match] = []
    for i, info in enumerate(files):
        await ctx.report_progress(i, len(files), f"Searching {info.name}")
        with (LOG_DIR / info.name).open(encoding="utf-8", errors="replace") as f:
            for line_no, line in enumerate(f, 1):
                if level and f" {level} " not in line:
                    continue
                if regex.search(line):
                    matches.append(Match(file=info.name, line_no=line_no, text=line.rstrip()[:300]))
                    if len(matches) >= limit:
                        return matches
    log.info("search %r: %d matches", pattern, len(matches))
    return matches


@mcp.resource("logs://{name}", mime_type="text/plain")
def log_resource(name: str) -> str:
    """The last 200 lines of one log file."""
    try:
        return tail_log(name, 200)
    except ToolError as exc:
        raise ResourceNotFoundError(str(exc)) from None


@mcp.prompt()
def explain_failures(name: str) -> str:
    """Ask the model to explain the errors in one log file."""
    return (
        f"Use tail_log to read the last 200 lines of {name!r} and search_logs for ERROR lines. "
        "List each distinct failure once, with the first time it happened, the likely cause "
        "and one concrete fix. Say so if the log shows no failures."
    )


if __name__ == "__main__":
    log.info("Serving logs from %s", LOG_DIR)
    mcp.run()  # stdio by default
