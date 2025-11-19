# main.py
import os
from dotenv import load_dotenv # type: ignore
from src.graph import build_graph

# Load API keys from .env
load_dotenv()

def main():
    # Ensure data exists
    csv_path = "data/data.csv"
    if not os.path.exists(csv_path):
        print(f"Error: {csv_path} not found. Please place your CSV file there.")
        return

    app = build_graph()
    
    query = input("\nEnter your data analysis request: ")
    
    print("\n--- Processing ---")
    inputs = {"csv_path": csv_path, "user_query": query}
    result = app.invoke(inputs)
    
    print("\n--- Final Output ---")
    if result.get("execution_error"):
        print("Execution Failed after retries.")
        print("Last Error:", result["execution_error"])
    else:
        print("Result:", result["execution_result"])
        if result.get("plot_saved"):
            print("Plot saved to: output/outputs.png\n")

if __name__ == "__main__":
    main()