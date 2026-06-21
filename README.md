# MarkdownMagic

GitHub-flavored markdown tools — table generator, TOC builder, and GFM preview.

## Tools

| Tool | Description |
|------|-------------|
| `generate_table` | Generate GitHub-flavored markdown tables from rows, headers, and alignment. |
| `build_toc` | Build a markdown table of contents from H1-H6 headings. |
| `gfm_render` | Render GFM markdown (tables, task lists, strikethrough, autolinks). |

## Pricing

| Tier | Price | Limits |
|------|-------|--------|
| Free | $0 | 50 calls/day |
| Pro | $7/mo | Unlimited |

Use the Pro test key `PROL_AGENTPAY_DEMO` for development.

## Install

```bash
git clone https://github.com/Rumblingb/markdownmagic.git
cd markdownmagic
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

```json
{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"build_toc","arguments":{"markdown":"# Hello\n## World\n### Foo"}}}
```

```json
{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"generate_table","arguments":{"headers":["Name","Value"],"rows":[["A","1"],["B","2"]],"align":["left","center"]}}}
```

## Architecture

- Direct MCP stdio (not FastMCP)
- JSON-RPC 2.0 over stdio with `asyncio.StreamReader` loop
- Handler methods: `initialize`, `tools/list`, `tools/call`
- Python stdlib only + `mcp>=1.0.0`
- Error-as-result pattern (no exceptions thrown)

## Error Handling

| Code | Meaning |
|------|---------|
| -32001 | Rate limit exceeded |
| -32601 | Method/tool not found |
| -32602 | Invalid params |
| -32603 | Internal error |

## License

MIT
