# Decisions

## 1. Changed from my first draft

`fizzwell/agent.py:26` (`MODEL_TOOLS = {"run_sql"}`). My first draft gave the model all five MCP tools. It took 8 to 12 round trips per question, mostly re-reading notes. Now the harness loads every note and the schema through MCP (`_system`, line 90) into a cached system prompt, and the model gets only `run_sql`. A question now takes 2 to 4 turns and costs about $0.03.

## 2. Wrong in the notes

To Growth Analytics:

> `data-notes.md` calls the 8 Sep UK rows "exact duplicates". They aren't: each copy has about 0.4% more spend and 1 more impression, so `SELECT DISTINCT` removes nothing. Please reword it to "group on the key". Also: 12 September US orders are labelled GBP but priced in USD, and SUMMER20 was redeemed until 22 Aug, not 20 Aug.

## 3. The answer I'd hold back

Q9. "Neither market hit 3.0" is right. But it treats the mislabelled orders as GBP, its last caveat is muddled, and US ROAS is overstated by three missing days of Meta spend. I'd fix those and propose a holdout test before naming any £ figure.
