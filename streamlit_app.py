import streamlit as st # type: ignore
import os
import pandas as pd # type: ignore
import uuid
import shutil
from dotenv import load_dotenv # type: ignore
from src.graph import build_graph

load_dotenv()

st.set_page_config(page_title="LangGraph Data Analyst", page_icon="📊")
st.title("📊 AI Data Analyst Agent")

# --- Sidebar: File Upload ---
with st.sidebar:
    st.header("Data Source")
    uploaded_file = st.file_uploader("Upload CSV", type=["csv"])
    
    if uploaded_file:
        os.makedirs("data", exist_ok=True)
        file_path = os.path.join("data", "uploaded_data.csv")
        with open(file_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
        
        try:
            df = pd.read_csv(file_path)
            st.dataframe(df.head(5))
            st.session_state["csv_path"] = file_path
        except Exception:
            st.error("Invalid CSV")

# --- Chat History Setup ---
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display existing chat history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if isinstance(msg["content"], dict):
            if msg["content"].get("code"):
                with st.expander("Show Code"):
                    st.code(msg["content"]["code"], language="python")
            
            if msg["content"].get("result"):
                st.write(msg["content"]["result"])
                
            if msg["content"].get("image"):
                # Streamlit re-renders, so it will pick up the unique path stored here
                if os.path.exists(msg["content"]["image"]):
                    st.image(msg["content"]["image"])
        else:
            st.write(msg["content"])

# --- User Input ---
if prompt := st.chat_input("Ask about your data..."):
    if "csv_path" not in st.session_state:
        st.error("Please upload a CSV file first.")
        st.stop()
    
    # Add User Message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.write(prompt)
    
    # Generate Response
    with st.chat_message("assistant"):
        with st.spinner("Analyzing..."):
            try:
                app = build_graph()
                
                # Prepare context for LLM (History logic)
                history_for_agent = []
                for m in st.session_state.messages[:-1]:
                    if m["role"] == "user":
                        history_for_agent.append({"role": "user", "content": m["content"]})
                    elif isinstance(m["content"], dict) and m["content"].get("code"):
                        history_for_agent.append({"role": "assistant", "content": m["content"]["code"]})
                
                inputs = {
                    "csv_path": st.session_state["csv_path"],
                    "user_query": prompt,
                    "chat_history": history_for_agent
                }
                
                final_state = app.invoke(inputs)
                
                result_pack = {
                    "code": final_state["generated_code"],
                    "result": final_state["execution_result"],
                    "image": None
                }
                
                # 1. Show Code
                with st.expander("Show Code"):
                    st.code(final_state["generated_code"], language="python")

                # 2. Show Result & Summary
                if final_state.get("execution_error"):
                    st.error(f"Execution Error: {final_state['execution_error']}")
                    result_pack["result"] = f"Error: {final_state['execution_error']}"
                else:
                    # Show the raw result
                    st.write(final_state["execution_result"])
                    
                    # Show the AI Explanation (NEW)
                    if final_state.get("final_explanation"):
                        st.success(f"💡 Insight: {final_state['final_explanation']}")
                        result_pack["explanation"] = final_state["final_explanation"] # Store for history if you want
                
                # 3. Handle Image (Unique Naming Fix)
                if final_state.get("plot_saved"):
                    src_path = "output/outputs.png"
                    if os.path.exists(src_path):
                        # Generate unique name
                        unique_id = uuid.uuid4().hex
                        unique_filename = f"plot_{unique_id}.png"
                        dest_path = os.path.join("output", unique_filename)
                        
                        # Move file
                        shutil.move(src_path, dest_path)
                        
                        # Display and Store
                        st.image(dest_path)
                        result_pack["image"] = dest_path
                
                st.session_state.messages.append({"role": "assistant", "content": result_pack})
                
            except Exception as e:
                st.error(f"System Error: {e}")