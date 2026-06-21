#!/usr/bin/env python3
"""
MarkdownMagic MCP Server
GitHub-flavored markdown preview, table generator, TOC builder.
"""

import asyncio
import json
import os
import sys
from datetime import datetime

FREE_CALLS_LIMIT = 50
PRO_KEY = os.environ.get("PROL_AGENTPAY_DEMO", "PROL_AGENTPAY_DEMO")

usage_log = []


def is_pro() -> bool:
    return os.environ.get("PROL_AGENTPAY_KEY", "") == PRO_KEY


def rate_limited() -> dict:
    return {
        "error": {
            "code": -32001,
            "message": "Rate limit exceeded. Use PRO key or upgrade.",
            "data": {"limit": FREE_CALLS_LIMIT},
        }
    }


def check_rate() -> dict | None:
    if not is_pro():
        if len(usage_log) >= FREE_CALLS_LIMIT:
            return rate_limited()
        usage_log.append(datetime.utcnow().isoformat())
    return None


def generate_table(rows, headers=None, align=None):
    if not rows:
        return "| |\n|---|\n| |"
    cols = len(rows[0]) if rows else (len(headers) if headers else 0)
    if headers:
        cols = len(headers)
    sep = ["---"] * cols
    if align:
        sep = [(":---:" if a == "center" else ("---:" if a == "right" else ":---")) for a in align]
    lines = []
    if headers:
        lines.append("| " + " | ".join(headers) + " |")
        lines.append("| " + " | ".join(sep) + " |")
    for r in rows:
        lines.append("| " + " | ".join([str(c) for c in r]) + " |")
    return "\n".join(lines)


def build_toc(markdown: str) -> str:
    toc = []
    for line in markdown.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            hashes, _, title = stripped.partition(" ")
            level = len(hashes)
            slug = title.lower().strip()
            slug = "".join(c if c.isalnum() or c == " " else "" for c in slug)
            slug = "-".join(slug.split())
            indent = "  " * (level - 1)
            toc.append(f"{indent}- [{title}](#{slug})")
    return "\n".join(toc)


def gfm_render(markdown: str) -> str:
    # Minimal GFM rendering: tables, strikethrough, task lists, autolinks
    lines = markdown.splitlines()
    out = []
    in_table = False
    for line in lines:
        if line.strip().startswith("|"):
            if not in_table:
                in_table = True
            out.append(line)
        else:
            if in_table:
                out.append("")
                in_table = False
            if line.startswith("- [ ] ") or line.startswith("- [x] "):
                checked = line.startswith("- [x] ")
                text = line[5:].strip()
                prefix = "- [x]" if checked else "- [ ]"
                out.append(f"<ul><li>{prefix} {text}</li></ul>")
            else:
                processed = line.replace("~~", "<del>").replace("~~", "</del>")
                out.append(processed)
    if in_table:
        out.append("")
    return "\n".join(out)


TOOLS = {
    "generate_table": {
        "name": "generate_table",
        "description": "Generate a GitHub-flavored markdown table from rows and headers.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "headers": {"type": "array", "items": {"type": "string"}, "description": "Table header cells"},
                "rows": {
                    "type": "array",
                    "items": {"type": "array", "items": {"type": "string"}},
                    "description": "Table rows, each an array of cell strings",
                },
                "align": {
                    "type": "array",
                    "items": {"type": "string"},
                    "enum": ["left", "center", "right"],
                    "description": "Column alignment (left/center/right)",
                },
            },
            "required": ["rows"],
        },
    },
    "build_toc": {
        "name": "build_toc",
        "description": "Build a markdown table of contents from headings.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "markdown": {
                    "type": "string",
                    "description": "Markdown source containing h1-h6 headings",
                }
            },
            "required": ["markdown"],
        },
    },
    "gfm_render": {
        "name": "gfm_render",
        "description": "Render GitHub-flavored markdown to HTML-ready markdown with tables, task lists, strikethrough.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "markdown": {
                    "type": "string",
                    "description": "GFM markdown text",
                }
            },
            "required": ["markdown"],
        },
    },
}


async def handle_request(request: dict) -> dict:
    method = request.get("method", "")
    params = request.get("params", {})
    req_id = request.get("id")

    if method == "initialize":
        return {"id": req_id, "result": {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}, "serverInfo": {"name": "markdownmagic", "version": "1.0.0"}}}
    if method == "tools/list":
        return {"id": req_id, "result": {"tools": list(TOOLS.values())}}
    if method == "tools/call":
        tool_name = params.get("name")
        arguments = params.get("arguments", {})
        blocked = check_rate()
        if blocked:
            return {"id": req_id, "result": {"content": [{"type": "text", "text": json.dumps(blocked)}], "isError": True}}

        if tool_name not in TOOLS:
            return {"id": req_id, "result": {"content": [{"type": "text", "text": json.dumps({"error": {"code": -32601, "message": "Tool not found"}})}], "isError": True}}

        try:
            if tool_name == "generate_table":
                rows = arguments.get("rows", [])
                headers = arguments.get("headers")
                align = arguments.get("align")
                if not rows and not headers:
                    return {"id": req_id, "result": {"content": [{"type": "text", "text": json.dumps({"error": {"code": -32602, "message": "rows or headers required"}})}], "isError": True}}
                result = generate_table(rows, headers, align)
            elif tool_name == "build_toc":
                markdown = arguments.get("markdown", "")
                result = build_toc(markdown)
            elif tool_name == "gfm_render":
                markdown = arguments.get("markdown", "")
                result = gfm_render(markdown)
            else:
                result = ""
        except Exception as e:
            return {"id": req_id, "result": {"content": [{"type": "text", "text": json.dumps({"error": {"code": -32603, "message": str(e)}})}], "isError": True}}

        return {"id": req_id, "result": {"content": [{"type": "text", "text": result}]}}

    return {"id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}


async def main_loop():
    reader = asyncio.StreamReader()
    protocol = asyncio.StreamReaderProtocol(reader)
    await asyncio.get_event_loop().connect_read_pipe(lambda: protocol, sys.stdin)
    writer_transport, writer_protocol = await asyncio.get_event_loop().connect_write_pipe(asyncio.streams.FlowControlMixin, sys.stdout)

    buffer = ""
    while True:
        data = await reader.read(1024)
        if not data:
            break
        buffer += data.decode("utf-8", errors="replace")
        while "\n" in buffer:
            line, buffer = buffer.split("\n", 1)
            line = line.strip()
            if not line:
                continue
            try:
                request = json.loads(line)
            except json.JSONDecodeError:
                continue
            response = await handle_request(request)
            encoded = json.dumps(response) + "\n"
            writer_transport.write(encoded.encode("utf-8"))
            await asyncio.sleep(0)


if __name__ == "__main__":
    try:
        asyncio.run(main_loop())
    except KeyboardInterrupt:
        pass
