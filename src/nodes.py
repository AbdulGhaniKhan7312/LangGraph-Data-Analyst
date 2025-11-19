# src/nodes.py
import os
from dotenv import load_dotenv # type: ignore
import pandas as pd # type: ignore
import tempfile
import io
from typing import Dict, Any

from langchain_openai import ChatOpenAI # type: ignore
from langchain.messages import SystemMessage, HumanMessage # type: ignore

from src.state import AgentState
from src.utils import clean_code_string, run_user_code_subprocess

# --- Setup LLM ---
# Load env vars immediately before initializing the LLM
load_dotenv() 

# We explicitly pull the variables to support your custom provider (Core42)
api_key = os.getenv("OPENAI_API_KEY")
base_url = os.getenv("OPENAI_API_BASE")
model_name = os.getenv("OPENAI_MODEL", "gpt-4") # Fallback to gpt-4 if not set

if not api_key:
    raise ValueError("OPENAI_API_KEY not found in .env file")

llm = ChatOpenAI(
    model=model_name,
    temperature=0,
    api_key=api_key,
    base_url=base_url  # <--- Crucial for your custom provider
)

def introspection_node(state: AgentState) -> Dict[str, Any]:
    csv_path = state["csv_path"]
    df = pd.read_csv(csv_path)
    
    # Pickle for the executor
    tmp_pickle = tempfile.NamedTemporaryFile(delete=False, suffix=".pkl")
    tmp_pickle.close()
    pd.to_pickle(df, tmp_pickle.name)
    
    # Context for LLM
    buffer = io.StringIO()
    df.info(buf=buffer)
    
    return {
        "df_pickle_path": tmp_pickle.name,
        "columns": df.columns.tolist(),
        "sample_data": df.head(3).to_markdown(),
        "retry_count": 0
    }

def codegen_node(state: AgentState) -> Dict[str, Any]:
    query = state["user_query"]
    sample = state["sample_data"]
    error = state.get("execution_error")
    chat_history = state.get("chat_history", [])
    
    # 1. Format History for the LLM
    # We want the LLM to see the previous interaction so it can edit its own code.
    history_context = ""
    if chat_history:
        history_context = "--- HISTORY OF CONVERSATION ---\n"
        for msg in chat_history:
            role = msg["role"]
            content = msg["content"]
            if role == "user":
                history_context += f"User: {content}\n"
            else:
                # The assistant's output in history is effectively the code it wrote previously
                history_context += f"Assistant (Previous Code): {content}\n"
        history_context += "--- END OF HISTORY ---\n"

    system_prompt = (
        "You are a Python Data Analysis Expert.\n"
        "RULES:\n"
        "1. Load dataframe: df = pd.read_pickle(DF_PICKLE_PATH)\n"
        "2. Save plots to 'outputs.png'.\n"
        "3. Store final text answer in variable `result`.\n"
        "4. Return ONLY valid Python code.\n"
        "5. IMPORTANT: When plotting line charts, ALWAYS sort the dataframe by the x-axis column first.\n" 
        "6. Use a relevant title and labels for the plot.\n"
        "7. If the User Request refers to previous context (e.g., 'make it red'), EDIT the previous code from history."
    )
    
    # Combine History + Current Data Context + Current Query
    user_prompt = (
        f"Data Sample:\n{sample}\n\n"
        f"{history_context}\n"
        f"Current User Query: {query}"
    )
    
    if error:
        user_prompt += f"\n\nFIX THIS ERROR:\n{error}"
        
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_prompt)
    ]
    
    response = llm.invoke(messages)
    code = clean_code_string(response.content)
    
    return {"generated_code": code}

def execution_node(state: AgentState) -> Dict[str, Any]:
    code = state["generated_code"]
    pickle_path = state["df_pickle_path"]
    
    result, error = run_user_code_subprocess(code, pickle_path)
    
    if error:
        return {"execution_error": error, "retry_count": state["retry_count"] + 1}
    
    return {
        "execution_result": result["result"],
        "plot_saved": result["plot_saved"],
        "execution_error": None
    }

# src/nodes.py (Add this function at the bottom)

def summarize_node(state: AgentState) -> Dict[str, Any]:
    query = state["user_query"]
    code = state["generated_code"]
    result = state["execution_result"]
    
    # If there was an error, we don't summarize
    if state.get("execution_error"):
        return {"final_explanation": "Analysis failed due to execution error."}
    
    system_prompt = (
        "You are a Senior Data Analyst. "
        "Your job is to explain the analysis results to a business user.\n"
        "RULES:\n"
        "1. Keep it concise (2-3 sentences).\n"
        "2. Interpret the numbers/plot contextually.\n"
        "3. Do NOT mention 'python', 'code', or 'dataframe'. Speak in business terms."
    )
    
    user_prompt = (
        f"User Query: {query}\n\n"
        f"Generated Script (for context on what was calculated):\n{code}\n\n"
        f"Execution Output: {result}\n\n"
        "Provide the business insight summary now."
    )
    
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_prompt)
    ]
    
    response = llm.invoke(messages)
    
    return {"final_explanation": response.content}