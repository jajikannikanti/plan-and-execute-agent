import json
from google import genai
from google.genai import types
import os, time
from dotenv import load_dotenv
from state import AgentState, SubTask
from pydantic import BaseModel
from typing import Literal

load_dotenv()

client = genai.Client()

REPLANNER_SYSTEM_PROMPT = """You just got a result back from one subtask.
Decide: does this change what the remaining subtasks should be?

Common triggers to revise:
- The subtask failed or found nothing (status: failed) — replace the
  remaining subtask(s) that depended on it with an alternative approach
  (different source, different search angle).
- The result reveals the original plan's remaining subtasks are now
  redundant, or missing something the goal actually needs.
"""

# the explicit structured schema that gemini must return
class ReplannerOutput(BaseModel):
    action : Literal["continue","revise"]
    updated_subtasks : list[SubTask] = [] # defaults to empty if continuing (no updates)

def replanner_node(state : AgentState) -> dict:

    print("⏳ Rate-limit guard: Sleeping for 12 seconds...")
    time.sleep(12)

    subtasks = state['subtasks']

    # isolate the task that just finished and remaining
    just_finished = next(t for t in subtasks if t.id == state["current_subtask_id"])
    remaining = [t for t in subtasks if t.status == 'pending']

    # infinite loop guardrails
    if(state["replan_count"] >= 3) :
        return {}

    response = client.models.generate_content(
        model="gemini-2.5-flash-lite",
        contents={
            f"Goal : {state['goal']}\n"
            f"Just Finished : {just_finished.model_dump_json()}\n"
            f"Remaining subtasks : {[t.model_dump() for t in remaining]}"
        },
        config=types.GenerateContentConfig(
            system_instruction=REPLANNER_SYSTEM_PROMPT,
            temperature=0.2,
            response_mime_type="application/json",
            response_schema=ReplannerOutput,
        )
    )

    parsed = ReplannerOutput.model_validate_json(response.text)

    if(parsed.action == 'continue'):
        return {}

    return {
        "subtasks" : parsed.updated_subtasks,
        "replan_count" : state['replan_count'] + 1
    }