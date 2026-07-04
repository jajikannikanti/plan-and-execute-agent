from pydantic import BaseModel, Field
from typing import Literal, Annotated, TypedDict

# if an llm creates an output with missing fields or other datatypes (not in an expected way), below function will throw an error
class SubTask(BaseModel):
    id : str
    description : str = Field(description="What to do, specific and actionable")
    # explains about how the str must be returned by llm, very strict
    expected_output : str = Field(description = "What success looks like")
    depends_on : list[str] = Field(default_factory=list)
    # if any dependencies(like one subtask depends on other) are present it returns a list, 
    # else it returns an [] without throwing an error
    status : Literal['pending','in_progress','done','failed'] = 'pending'
    # status of the subtask, literal restricts options to these four and defaults to pending
    result : str | None
    # result at starting is none

# plan a task
class Plan(BaseModel):
    plan : str
    subtasks : list[SubTask] # list of subtasks provided above for step-by-step execution

# a function that takes a list of existing subtasks and currently updated ones and returns a list (merged)
def merge_subtasks(existing : list[SubTask], updates : list[SubTask]) -> list[SubTask]:
    """"Replace subtasks by id, keep the rest untouched — this is the reducer
    LangGraph uses to merge partial updates instead of overwriting the whole list."""
    by_id = {t.id : t for t in existing}
    # converts the subtask into a dictionary where id is the key
    for t in updates:
        by_id[t.id] = t
        # updates the list by replacing old with new updates
    return list(by_id.values())

class AgentState(TypedDict):
    goal : str
    subtasks : Annotated[list[SubTask],merge_subtasks]
    # this key holds list of subtasks , but whenever a node returns update, it will not replace the whole list
    # instead, it will add the updates by passing old list and updates to merge_subtasks functions
    current_subtask_id : str | None
    final_report : str | None
    # final compilation of all the work, when graph reaches last node
    replan_count : int
    # how many times agent went wrong and needed replanning, limits to a particular number so it doesnt loop forever
