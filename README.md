# Build an MCP Server in Python with the v2 SDK (Tested)

Build an MCP server in Python with the v2 SDK: tools, resources and prompts that let Claude read your script logs. Tested code, plus the v1 code that breaks.

Full walkthrough, explanations and test results: [Build an MCP Server in Python with the v2 SDK (Tested)](https://ctrlautomate.dev/blog/build-mcp-server-python)

## Files

- `hello_server.py`
- `logs_server.py`
- `test_logs_server.py`
- `try_client.py`

## Install

The post installs the dependencies with:

```bash
uv add "mcp==2.3.0"
```

Or with pip: `pip install -r requirements.txt`.

## Tested with

Python 3.11, Python 3.14, mcp 2.3.0, MCP Inspector 2.12.0, Claude Code 2.1.309, Linux (tested 2026-12-13).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

More code from the blog: [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code). Blog: [Ctrl+Automate](https://ctrlautomate.dev).

## License

MIT
