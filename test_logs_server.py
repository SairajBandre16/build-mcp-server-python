import pytest

from mcp import Client

import logs_server


@pytest.fixture
def log_dir(tmp_path, monkeypatch):
    (tmp_path / "backup.log").write_text(
        "2026-10-22 02:00:41 INFO backup: wrote projects.zip\n"
        "2026-10-22 02:00:42 ERROR backup: verify failed: Bad CRC-32\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(logs_server, "LOG_DIR", tmp_path)
    return tmp_path


@pytest.mark.anyio
async def test_search_finds_error(log_dir):
    async with Client(logs_server.mcp) as client:  # in memory, no subprocess
        result = await client.call_tool("search_logs", {"pattern": "crc", "level": "ERROR"})
    assert not result.is_error
    [match] = result.structured_content["result"]
    assert match["line_no"] == 2


@pytest.mark.anyio
async def test_tail_refuses_paths_outside_log_dir(log_dir):
    async with Client(logs_server.mcp) as client:
        result = await client.call_tool("tail_log", {"name": "../secrets.env"})
    assert result.is_error
    assert "outside the log folder" in result.content[0].text
