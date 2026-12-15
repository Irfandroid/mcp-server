"""MCP server with a browser for its tools.

Run: python app.py  ->  http://127.0.0.1:8796
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

import ui  # noqa: E402

REPO = "https://github.com/Irfandroid/mcp-server"
app = FastAPI(title="MCP server")
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
_BUNDLE: dict | None = None


async def bundle() -> dict:
    global _BUNDLE
    if _BUNDLE is not None:
        return _BUNDLE
    from fastmcp import Client
    from fastmcp.client.transports import PythonStdioTransport

    transport = PythonStdioTransport(ROOT / "server.py", python_cmd=sys.executable, cwd=str(ROOT))
    async with Client(transport) as client:
        tools = await client.list_tools()
        resource = await client.read_resource("docs://handbook")
        _BUNDLE = {"tools": [json.loads(tool.model_dump_json()) for tool in tools],
                   "resource": resource[0].text}
    return _BUNDLE


async def call(name: str, arguments: dict) -> str:
    from fastmcp import Client
    from fastmcp.client.transports import PythonStdioTransport

    transport = PythonStdioTransport(ROOT / "server.py", python_cmd=sys.executable, cwd=str(ROOT))
    async with Client(transport) as client:
        result = await client.call_tool(name, arguments)
        data = getattr(result, "data", None)
        payload = {"data": data} if data is not None else {
            "text": [getattr(item, "text", str(item)) for item in result.content]}
        return json.dumps(payload, indent=2)


def page(result: str = "", bundle_data: dict | None = None, error: str = "") -> str:
    bundle_data = bundle_data or {"tools": [], "resource": ""}
    tools = "".join(
        f'<div class="tool-card"><b>{ui.esc(tool["name"])}</b>'
        f'<p>{ui.esc(tool.get("description", ""))}</p></div>'
        for tool in bundle_data["tools"])
    body = f"""
      <div>{tools or '<p class="empty">Loading tools…</p>'}</div>
      <form class="form" method="post" action="/search" style="margin-top:16px">
        {ui.field("Search the handbook", "query", "rag", type="text")}
        {ui.submit("Call search_docs over MCP")}
      </form>
      <form class="form" method="post" action="/rate" style="margin-top:16px;padding-top:16px;border-top:1px solid var(--line)">
        {ui.field("Currency", "currency", "USD", type="text")}
        {ui.submit("Call get_exchange_rate over MCP")}
      </form>
      {f'<div class="result" role="status" aria-live="polite">{result}</div>' if result else ''}
      {f'<p class="note warn">{ui.esc(error)}</p>' if error else ''}
      <details><summary>Read the docs://handbook resource</summary>
        <pre style="margin-top:8px">{ui.esc(bundle_data["resource"])}</pre>
      </details>"""
    return ui.layout(
        number="06", level="Agentic", title="MCP server",
        summary="Two tools and a handbook resource served over MCP stdio. The page spawns the server as a subprocess for every call, so there is no port and no shared state.",
        stack=["FastMCP", "stdio", "JSON-RPC"],
        body=body, result="",
        evidence=[("Transport", "stdio"), ("Tools", "2"), ("Resource", "docs://handbook"), ("Test", "real round trip")],
        note="A call that fails (for example an unknown currency) is reported as an error, not a zero.",
        repo=REPO)


@app.get("/", response_class=HTMLResponse)
async def index():
    try:
        data = await bundle()
        return page(bundle_data=data)
    except Exception as exc:
        return page(error=f"Could not start the MCP server: {exc}")


@app.post("/search", response_class=HTMLResponse)
async def search(request: Request, query: str = Form("")):
    try:
        data = await bundle()
        result = await call("search_docs", {"query": query})
        return page(f"<pre>{ui.esc(result)}</pre>", data)
    except Exception as exc:
        return page(error=str(exc))


@app.post("/rate", response_class=HTMLResponse)
async def rate(request: Request, currency: str = Form("USD")):
    try:
        data = await bundle()
        result = await call("get_exchange_rate", {"currency": currency})
        return page(f"<pre>{ui.esc(result)}</pre>", data)
    except Exception as exc:
        return page(error=str(exc), bundle_data=_BUNDLE or {"tools": [], "resource": ""})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8796, log_level="warning")
