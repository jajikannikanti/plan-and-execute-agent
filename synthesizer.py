from google import genai
from google.genai import types
import os
from dotenv import load_dotenv
from state import AgentState

client = genai.Client()

SYNTHESIZER_SYSTEM_PROMPT = """You are a technical writer. You will receive
a goal and a set of research findings from multiple subtasks. Write a
coherent report that directly answers the goal. Do not just concatenate
the findings — synthesize them into a narrative with comparisons where relevant."""

def synthesizer_node(state: AgentState) -> dict:
    # format all findings into clear structure
    findings = "\n\n".join(
        f"### {t.description}\n{t.result}"
        for t in AgentState['subtasks'] if t.result
    )

    response = client.models.generate_content(
        model="gemini-2.5-flash-lite",
        contents=f"Goal:{state['goal']}\n\nFindings:{findings}",
        config=types.GenerateContentConfig(
            system_instruction=SYNTHESIZER_SYSTEM_PROMPT,
            temperature=0.4,
        )
    )

    return {"final_report" : response.text}