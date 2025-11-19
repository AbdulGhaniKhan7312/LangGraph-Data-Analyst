# 📊 AI Agentic Data Analyst

A multi-agent system built with **LangGraph**, **LangChain**, and **Streamlit** that can autonomously analyze data, generate Python code, visualize results, and provide business insights.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![LangGraph](https://img.shields.io/badge/AI-LangGraph-orange)
![Streamlit](https://img.shields.io/badge/Frontend-Streamlit-red)

## 🚀 Capabilities

- **Autonomy:** Takes a CSV file and a natural language query (e.g., *"Plot sales trend over time"*) and autonomously writes the necessary Python code.
- **Safe Execution:** Runs generated code in a sandboxed subprocess to ensure stability.
- **Self-Correction:** If the generated code fails (e.g., syntax error), the agent feeds the error back to the LLM, fixes the code, and retries automatically.
- **Visualization:** Generates Matplotlib/Seaborn charts and renders them directly in the chat interface.
- **Contextual Memory:** Remembers previous questions (e.g., *"Now filter that by Age > 30"*) for a conversational analysis experience.
- **Insight Generation:** Provides a text summary explaining the findings in business terms.

## 🏗️ Architecture

This project uses a **Sequential Multi-Agent Graph**:

1.  **Introspector Node:** Loads the CSV and extracts schema/dtypes to understand the data structure.
2.  **Coder Node:** Uses GPT-4 (via LangChain) to generate pandas/matplotlib code based on the user query and data schema.
3.  **Executor Node:** Executes the code in a local isolated environment.
4.  **Debugger Loop:** If execution fails, the flow returns to the *Coder Node* with the error trace for fixing.
5.  **Summarizer Node:** Upon success, analyzes the result and generates a concise insight.

## 🛠️ Installation

1. **Clone the repository**
   ```bash
   git clone [https://github.com/YOUR_USERNAME/langgraph-data-analyst.git](https://github.com/YOUR_USERNAME/langgraph-data-analyst.git)
   cd langgraph-data-analyst
   ```

2. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up Environment Variables Create a .env file in the root directory:**
   ```bash
   OPENAI_API_KEY=sk-your-key-here
   OPENAI_API_BASE=https://your-api-endpoint/v1/
   OPENAI_MODEL=gpt-4
   ```

4. **Run the Application**
   ```bash
   streamlit run streamlit_app.py
   ```

## 📂 Project Structure
    ```
    .
    ├── data/                   # Data storage (gitignored)
    ├── output/                 # Generated plots (gitignored)
    ├── src/
    │   ├── graph.py            # LangGraph state machine definition
    │   ├── nodes.py            # Core agent logic (Introspect, Code, Execute)
    │   ├── state.py            # Graph State definition (TypedDict)
    │   └── utils.py            # Sandboxed execution helpers
    ├── streamlit_app.py        # Frontend UI
    └── requirements.txt        # Python dependencies
    ```