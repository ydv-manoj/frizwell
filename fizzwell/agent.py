"""The assistant: Claude + the Fizzwell MCP tools, in a hand-written tool loop.

Flow for one question:
  1. router.route()  -> optional Gemini Decisions-API hint (never a gate)
  2. start the MCP server over stdio, list its tools, declare them to Claude
  3. loop: Claude asks for tool calls -> we run them via MCP -> send results back
  4. return Claude's answer + a working log written by this code (not the model)
"""
import json
import os
import sys
from pathlib import Path

import anthropic
from dotenv import load_dotenv
from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

from fizzwell import router

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")
MODEL = os.environ.get("FIZZWELL_MODEL", "claude-sonnet-5-5")  # e.g. claude-haiku-5-5
EFFORT = "high"
MAX_STEPS = 20
MODEL_TOOLS = {"run_sql"}  # notes + schema are preloaded into the cached system prompt
# USD per 1M tokens: input, 5-min cache write, cache read, output (for the cost line in the log)
PRICES = {"claude-sonnet-5-5": (2.0, 2.5, 0.10, 10.0), "claude-haiku-5-5": (0.10, 0.125, 0.01, 0.50),
          "claude-opus-5-5": (4.0, 5.0, 0.20, 20.0)}

SYSTEM_PROMPT = """You are Fizzwell's performance analyst. Answer growth questions from the data
warehouse (via run_sql) and the analytics team's notes (below).

All of the analytics team's notes and the warehouse schema are included at the end of this
prompt. The notes are the source of truth for definitions; a note marked SUPERSEDED must not be
used for current reporting. Data is reachable only through the run_sql tool.

Be efficient with tool calls (each round trip costs time and money):
- Plan the queries first. Issue independent queries as parallel tool calls in the same turn,
  and compute several numbers in one query where you can.
- Don't re-query what the schema below already tells you.

Working rules:
- Apply every known data issue from data-notes.md that overlaps the period/market you report on.
  When it says to de-duplicate on a key, group by that key (keep one row per key, e.g. MIN(rowid));
  do not rely on SELECT DISTINCT, and check the row counts before and after.
- Sanity-check the data you use (e.g. a currency label that doesn't fit its market, values outside
  documented dates). Mention anything odd you find as a caveat; don't silently fix or ignore it.
- Follow reporting-conventions.md for currency, FX, rounding and dates.
- If the question states a figure or claim, check it against the data first. If the premise is
  wrong or misleading, say so plainly before anything else.
- If the data can't answer the question, say so, say why (cite the note), and offer the nearest
  thing the data can answer. Never invent or estimate silently.
- For "why" questions, look for evidence (mix shifts, promotions, data issues, platform vs store
  numbers) and separate what the data shows from what is a hypothesis.
- For recommendations, say what the data supports and what it can't support.

Rounding: ratios such as ROAS to 2 decimal places, so small gaps stay visible; otherwise follow
reporting-conventions.md.

If the question asks for the answer as you'd send it to a named person, open with a short, plain
message to them (2-4 sentences, their language, no jargon), then give the sections below.

Final answer format (Markdown, concise, under ~250 words):
**Answer:** one or two sentences with the number(s).
**Period & market:** ...
**How it was worked out:** the definition used and the key steps (filters, de-duplication, FX).
**Notes used:** file names.
**Caveats:** data issues, assumptions, anything the reader must know. Write "None" if none.
"""


def _client() -> anthropic.AsyncAnthropic:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("ANTHROPIC_API_KEY is not set (put it in .env).")
    return anthropic.AsyncAnthropic(max_retries=4)  # retries 429/5xx/529 with backoff


def _claude_tools(mcp_tools) -> list[dict]:
    """Translate MCP tool definitions into Claude tool definitions (sorted: stable cache prefix)."""
    return [{"name": t.name, "description": t.description or "", "input_schema": t.input_schema}
            for t in sorted(mcp_tools, key=lambda t: t.name) if t.name in MODEL_TOOLS]


async def _call(mcp: ClientSession, name: str, args: dict | None = None) -> str:
    res = await mcp.call_tool(name, args or {})
    return "\n".join(c.text for c in res.content if hasattr(c, "text"))


async def _system(mcp: ClientSession) -> list[dict]:
    """Rules + every note + schema, fetched through MCP. Byte-identical for every question, so
    it is written to the prompt cache once and then read at ~5% of the input price."""
    names = sorted(n["name"] for n in json.loads(await _call(mcp, "list_notes")))
    notes = [f"<note name=\"{n}\">\n{await _call(mcp, 'read_note', {'name': n})}\n</note>"
             for n in names]
    context = ("<notes>\n" + "\n".join(notes) + "\n</notes>\n\n<schema>\n"
               + await _call(mcp, "describe_schema") + "\n</schema>")
    return [{"type": "text", "text": SYSTEM_PROMPT},
            {"type": "text", "text": context, "cache_control": {"type": "ephemeral"}}]


def _cost(usage: dict) -> float:
    p_in, p_write, p_read, p_out = PRICES.get(MODEL, PRICES["claude-sonnet-5-5"])
    return (usage["input"] * p_in + usage["cache_write"] * p_write
            + usage["cache_read"] * p_read + usage["output"] * p_out) / 1e6


def _log_line(name: str, args: dict, result: str) -> str:
    if name == "run_sql":
        try:
            r = json.loads(result)
            outcome = r.get("error") or f"{r['row_count']} row(s)"
        except (ValueError, KeyError):
            outcome = "?"
        return f"[sql] {' '.join(args.get('query', '').split())}\n      -> {outcome}"
    return f"[{name}] {json.dumps(args) if args else ''}".rstrip()


async def answer(question: str) -> str:
    client = _client()

    try:
        hint = router.route(question)
    except Exception as e:  # the router is optional; never fail the question on it
        hint = {"router_error": f"{type(e).__name__}: {e}"}
    print(f"  [router] {hint}", file=sys.stderr, flush=True)

    params = StdioServerParameters(command=sys.executable,
                                   args=["-m", "fizzwell.mcp_server"], cwd=str(ROOT))
    working = []
    usage = {"input": 0, "cache_read": 0, "cache_write": 0, "output": 0}
    async with stdio_client(params) as streams:
        async with ClientSession(*streams[:2]) as mcp:
            await mcp.initialize()
            tools = _claude_tools((await mcp.list_tools()).tools)
            system = await _system(mcp)

            messages = [{"role": "user", "content": (
                f"Question: {question}\n\nRouter hint (calibrated classifier, may be wrong; "
                f"verify against data): {json.dumps(hint)}")}]

            for _ in range(MAX_STEPS):
                resp = await client.messages.create(
                    model=MODEL, max_tokens=16000, system=system, tools=tools,
                    messages=messages, output_config={"effort": EFFORT},
                    cache_control={"type": "ephemeral"})  # caches the growing conversation
                u = resp.usage
                usage["input"] += u.input_tokens
                usage["cache_read"] += u.cache_read_input_tokens or 0
                usage["cache_write"] += u.cache_creation_input_tokens or 0
                usage["output"] += u.output_tokens
                print(f"  [model] stop={resp.stop_reason} blocks={[b.type for b in resp.content]} "
                      f"cache_read={u.cache_read_input_tokens} write={u.cache_creation_input_tokens} "
                      f"in={u.input_tokens} out={u.output_tokens}",
                      file=sys.stderr, flush=True)

                messages.append({"role": "assistant", "content": resp.content})
                calls = [b for b in resp.content if b.type == "tool_use"]
                if resp.stop_reason != "tool_use" or not calls:
                    break
                results = []
                for call in calls:
                    if call.name in MODEL_TOOLS:
                        text = await _call(mcp, call.name, call.input)
                    else:
                        text = json.dumps({"error": f"unknown tool {call.name}"})
                    working.append(_log_line(call.name, call.input, text))
                    print(f"  {working[-1].splitlines()[0][:140]}", file=sys.stderr, flush=True)
                    results.append({"type": "tool_result", "tool_use_id": call.id,
                                    "content": text})
                messages.append({"role": "user", "content": results})
            else:
                working.append(f"[stopped] hit MAX_STEPS={MAX_STEPS}")

    final = "\n".join(b.text for b in resp.content if b.type == "text").strip()
    if not final:
        final = f"(no answer; stop_reason: {resp.stop_reason})"
    return "\n".join([
        final, "",
        "<details><summary>Working (logged by the harness)</summary>", "",
        "```",
        f"router ({router.DECISION_MODEL}): {json.dumps(hint)}",
        f"model: {MODEL} (effort={EFFORT}), tokens: input={usage['input']} "
        f"cache_read={usage['cache_read']} cache_write={usage['cache_write']} "
        f"output={usage['output']}  ~${_cost(usage):.3f}",
        "notes + schema: all preloaded via MCP (list_notes, read_note, describe_schema)",
        *working,
        "```", "</details>",
    ])
