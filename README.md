# Project 6 — Autonomous Web Research Agent with Planning

Plan-then-execute pattern: a planner commits to a structured task plan upfront, an executor works through subtasks one at a time, a replanner revises remaining steps when reality doesn't match expectations, and a synthesizer turns accumulated findings into a coherent report.

## Why plan-and-execute over ReAct

A ReAct agent interleaves thought → action → observation in one continuous loop, carrying full history as context. On long-horizon tasks this causes goal drift (by step 15 it's reasoning about the last tool result, not the original goal) and no structured recovery (a failed step just gets reacted to in the moment, with nothing representing "this should change my next 3 steps"). Plan-and-execute fixes both by separating planning from execution and giving replanning its own explicit node.

## Architecture

```
project6-research-agent/
├── .env                      # TAVILY_API_KEY, GEMINI_API_KEY
├── requirements.txt
├── state.py                  # Subtask, Plan, AgentState, merge_subtasks reducer
├── planner.py                # planner_node + PLANNER_SYSTEM_PROMPT
├── executor.py                # executor_node, get_ready_subtask, tavily client
├── replanner.py               # replanner_node + REPLANNER_SYSTEM_PROMPT
├── synthesizer.py             # synthesizer_node + SYNTHESIZER_SYSTEM_PROMPT
├── graph.py                   # StateGraph wiring, route_after_replan, compile()
├── main.py                    # entry point — invoke app with a goal, print report
└── scraping/
    └── fetch.py               # BeautifulSoup + Playwright helpers for full-page fetches
```

## Nodes

**Planner** — takes the goal, outputs a JSON list of subtasks (`description`, `expected_output`, `depends_on`), validated with Pydantic. Runs once. Never sees search results — keeping its context narrow is what keeps the plan coherent.

**Executor** — picks one subtask whose dependencies are all `done`, runs it via Gemini + Tavily search (falling back to `scraping/fetch.py` for full-page content), writes the result back. Its prompt deliberately ignores the overall goal — narrow context per subtask, opposite of ReAct.

**Replanner** — runs after each subtask. Checks whether the result changes the remaining plan (a failed subtask, a source that doesn't exist, a finding that makes later subtasks redundant). Can revise remaining subtasks without restarting. Capped at `replan_count` to prevent infinite revision loops.

**Synthesizer** — runs once, after all subtasks are `done`/`failed`. Prompt is purely about writing quality, not reasoning — turns accumulated `.result` fields into one coherent report.

## Setup

```bash
pip install google-generativeai tavily-python langgraph "pydantic>=2" playwright beautifulsoup4 requests python-dotenv
playwright install chromium
```

`.env`:
```
GEMINI_API_KEY=...
TAVILY_API_KEY=...
```

## Run

```bash
python main.py
```

Default test case in `main.py`: *"research the current state of open-source LLM training frameworks, compare three of them, and write a technical summary."* Watch the planner decompose it into parallel per-framework subtasks, the executor gather info across multiple searches, and the replanner adjust when a framework's docs are unavailable.

## Debugging tip

Add a `--verbose` flag to `main.py` that prints each subtask's status transition (`pending → in_progress → done/failed`) as the graph runs. The replanner is the easiest node to get lazy and always return `{"action": "continue"}` — test it by deliberately feeding a `failed` subtask early and confirming it actually revises.