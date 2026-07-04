from langgraph.graph import StateGraph,END
from state import SubTask, AgentState
from planner import planner_node
from executor import executor_node
from replanner import replanner_node
from synthesizer import synthesizer_node

# the below function checks if all the tasks are completed(done/failed), and then return true if all are completed
# else return false even if one task is pending
def all_done(subtasks : list[SubTask]) -> bool :
    return all(t.status in ("done", "failed") for t in subtasks)

def route_after_replan(state : AgentState) -> str:
    if all_done(state['subtasks']):
        return "synthesizer"
    return "executor"

graph = StateGraph(AgentState)

graph.add_node("planner",planner_node)
graph.add_node("executor",executor_node)
graph.add_node("replanner",replanner_node)
graph.add_node("synthesizer",synthesizer_node)

graph.set_entry_point("planner")

graph.add_edge("planner","executor")
graph.add_edge("executor","replanner")

graph.add_conditional_edges("replanner", route_after_replan,{
    "executor" : "executor",
    "synthesizer" : "synthesizer",
})

graph.add_edge("synthesizer",END)

app = graph.compile()
# compile the graph into runnable item