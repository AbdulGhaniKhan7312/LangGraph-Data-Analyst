from typing import TypedDict, List, Any, Dict

class AgentState(TypedDict):
    # Inputs
    csv_path: str
    user_query: str
    chat_history: List[Dict[str, str]] # <-- NEW: Stores past conversation
    
    # Internal Data Processing
    df_pickle_path: str
    columns: List[str]
    sample_data: str
    
    # Generation & Execution
    generated_code: str
    execution_result: Any
    execution_error: str
    plot_saved: bool

    final_explanation: str
    
    # Flow Control
    retry_count: int