# Fizzwell performance assistant

Ask a plain-English growth question; get the number, period & market, how it was worked out, the notes it relied on, caveats, and a harness-written log of every SQL query and note it read.

## Run it

```bash
echo 'ANTHROPIC_API_KEY=...' > .env       # required
echo 'GEMINI_API_KEY=...' >> .env         # optional: enables the router hint
./run.sh "What was UK CAC in September 2026?"
./run.sh --all                            # the 10 brief questions -> answers.md
```
`run.sh` creates `.venv` and installs `requirements.txt` on first run (Python ≥ 3.10).
Tests: `.venv/bin/python -m pytest -q`. Independent answer check: `.venv/bin/python verify.py`.

## Design

```
question ─▶ router.py  gemini-decision-1 (optional, ~200 ms): question type,
            │          "states a claim to check?", "needs ad/creative-level data?"  → hint only
            ▼
          agent.py     claude-sonnet-5-5, Messages API, hand-written tool loop
            │  function calls
            ▼
          MCP client ──stdio──▶ mcp_server.py: describe_schema · run_sql · list_notes · read_note · search_notes
                                     │                         │
                                  db.py (read-only)         notes.py (data/docs/*.md)
```

- **Models:** the agent runs on `claude-sonnet-5-5` (effort `high`, prompt caching on the growing conversation). Switch with `FIZZWELL_MODEL=claude-haiku-5-5`. I started on `gemini-4-hydrogen`, but the free tier allows 20 requests a day and one question takes 8 to 12, so it couldn't produce the 10 answers. `gemini-decision-1` (free tier 10,000 requests a day) still gives a calibrated hint on question type and premise; it is passed to the agent as a hint, never blocks a question, and is skipped when no Gemini key is set.
- **MCP** keeps the data access separate from the model: the same server works in Claude Desktop, Claude Code or Gemini CLI.
- **Read-only, three ways:** a `mode=ro` URI, `PRAGMA query_only`, and an SQLite authorizer that allows only reads. Results are capped at 100 rows. `tests/test_readonly.py` checks that writes fail.
- **Generic tools, not one tool per metric**, so unseen questions work. Definitions come from the notes, which the system prompt requires reading on every question. The superseded v1 definitions are ignored.
- **Notes are preloaded, not retrieved.** The 14 notes total 6 KB (about 4.4k tokens with the schema). The harness fetches them through MCP into a cached system prompt, so the model needs no note tools and no vector store. The MCP server still offers `list_notes`, `read_note` and `search_notes` to other clients.
- **The working log is written by the harness, not the model**, so the audit trail can't be hallucinated.
- **No framework.** The loop in `fizzwell/agent.py` is about 40 lines, and every line can be explained or changed.
- **Cost:** about $0.02 to $0.03 per question, and about $0.25 for all 10. Each answer's log shows its tokens and cost.

## How I checked the answers

`verify.py` is my own hand-written SQL for each question. The assistant never sees it. Every number in `answers.md` that `verify.py` covers matches: Q1 1,049/755, Q2 £41.96, Q3 Google 4.02, Q4 42.1%→67.1%, Q5 1.42/2.82/1.45, Q6 $24,945→$25,411, Q7 47.4%/39.9%, Q9 1.45/1.12. Q10 is correctly declined. I also read each logged query to confirm de-duplication, FX conversion and the v2 definitions were applied. The weak spots are listed in `DECISIONS.md`.
