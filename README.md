# MCP server

Two tools and a resource served over MCP stdio, with a browser for both.

## Run

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py          # http://127.0.0.1:8796
pytest -q
```

## What it shows

- search_docs and get_exchange_rate over JSON-RPC stdio.
- The page spawns server.py as a subprocess for every call.
- Unknown currencies fail loudly.
- The handbook resource is rendered in the page.

## Result

| Metric | Value |
|---|---|
| Transport | stdio |
| Tools | 2 |
| Resource | docs://handbook |
| Test | real round trip |

MIT licensed.
