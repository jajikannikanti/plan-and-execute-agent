from tavily import TavilyClient
from google import genai
from google.genai import types
import os
from dotenv import load_dotenv
from state import AgentState, SubTask
import time

load_dotenv()

# tavily is used by ai agents to scrape web, provide real time info in an llm friendly format
tavily = TavilyClient()
client = genai.Client()

def get_ready_subtask(subtasks : list[SubTask]) -> SubTask | None : 
    """Finds a subtask that is 'pending' and whose dependencies are all 'done'."""
    done_ids = {t.id for t in subtasks if t.status=='done'}
    for t in subtasks:
        # checks if a subtask (pending) which depends on another subtask is done or not,
        # if done , it is next in line to be processed
        if t.status=='pending' and set(t.depends_on).issubset(done_ids):
            return t
        return None
        # returns none if no subtasks are pending/ depending task failed or it is still in pending state

EXECUTOR_SYSTEM_PROMPT = """You are a research executor. You have ONE subtask.
Do not think about the overall goal — just accomplish this subtask using the
search tool, then summarize what you found relative to the expected output."""

def executor_node(state : AgentState) -> dict:

    print("⏳ Rate-limit guard: Sleeping for 12 seconds...")
    time.sleep(12)

    subtask = get_ready_subtask(state['subtasks'])
    # if no subtask is ready, it return {} to prevent a crashout
    if subtask is None:
        return {}
    # fire off tavily and get 5 relevant results in JSON format
    search_results = tavily.search(query = subtask.description, max_results = 5)
    # raw data contains too much noise(like code, ads etc), so grab first 500 tokens from each article and build a neat string
    context = '\n'.join(
        f"-{r['title']}: {r['content'][:500]}"
        for r in search_results['results'])

    # add a guardrail to this, if a search fails we dont pass an empty string to gemini
    if not search_results['results']:
        subtask.status = 'failed'
        subtask.result = "No search results are found."
        return {"subtasks" : [subtask], "current_subtask_id" : subtask.id}

    response = client.models.generate_content(
        model = "gemini-2.5-flash-lite",
        contents = {
            f"subtask: {subtask.description}\n"
            f"Expected output : {subtask.expected_output}\n"
            f"Search results : {context}"
        },
        config = types.GenerateContentConfig(
            system_instruction=EXECUTOR_SYSTEM_PROMPT,
            temperature=0.3,
        )
    )

    subtask.status = 'done'
    subtask.result = response.text

    return {"subtasks" : [subtask], "current_subtask_id" : subtask.id}


