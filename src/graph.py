# src/graph.py
from langgraph.graph import StateGraph, END # type: ignore
from src.state import AgentState
from src.nodes import introspection_node, codegen_node, execution_node, summarize_node # <--- Import new node

def router(state: AgentState) -> str:
    if not state.get("execution_error"):
        return "summarize" # <--- Success leads to summary
    if state["retry_count"] > 2:
        return "finish"
    return "retry"

def build_graph():
    workflow = StateGraph(AgentState)
    
    workflow.add_node("introspect", introspection_node)
    workflow.add_node("codegen", codegen_node)
    workflow.add_node("execute", execution_node)
    workflow.add_node("summarize", summarize_node) # <--- Add Node
    
    workflow.set_entry_point("introspect")
    
    workflow.add_edge("introspect", "codegen")
    workflow.add_edge("codegen", "execute")
    
    # Update Conditional Edge
    workflow.add_conditional_edges(
        "execute",
        router,
        {
            "retry": "codegen",
            "summarize": "summarize", # <--- Go to summary on success
            "finish": END             # <--- Fail gracefully
        }
    )
    
    # Summary always ends the flow
    workflow.add_edge("summarize", END)
    
    return workflow.compile()