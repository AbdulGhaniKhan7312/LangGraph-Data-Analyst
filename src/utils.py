# src/utils.py
import re
import sys
import json
import tempfile
import subprocess
import textwrap
import shutil
import os
from typing import Tuple, Optional, Any

# --- 1. Code Cleaning ---
def clean_code_string(code_text: str) -> str:
    """Strips markdown formatting like ```python ... ``` from the LLM output."""
    pattern = r"```python\s*(.*?)\s*```"
    match = re.search(pattern, code_text, re.DOTALL)
    if match:
        return match.group(1)
    
    pattern_generic = r"```\s*(.*?)\s*```"
    match_generic = re.search(pattern_generic, code_text, re.DOTALL)
    if match_generic:
        return match_generic.group(1)
    
    return code_text

# --- 2. Subprocess Runner ---
RUNNER_SCRIPT = textwrap.dedent("""
import sys, json, traceback, os
import pandas as pd
import matplotlib.pyplot as plt

DF_PICKLE_PATH = r"{df_pickle}"
USER_CODE = {user_code_repr}

try:
    # provide globals and locals
    local_vars = {{}}
    global_vars = {{'DF_PICKLE_PATH': DF_PICKLE_PATH, 'pd': pd, 'plt': plt}}

    # execute user code
    exec(USER_CODE, global_vars, local_vars)

    result = local_vars.get('result', None)

    # convert result to JSON-safe (simple implementation)
    def _safe(o):
        try:
            return json.dumps(o) # Check if serializable
            return o
        except:
            return str(o)

    # We just store the raw result, the parent process will handle JSON encoding if needed
    # For this script, we just serialize the final output to a temp file
    out_data = {{ "result": str(result) if result is not None else None }}
    
    with open('result.json', 'w', encoding='utf-8') as f:
        json.dump(out_data, f)

    print('RUN_OK')
except Exception:
    tb = traceback.format_exc()
    print('RUN_ERROR', file=sys.stderr)
    print(tb, file=sys.stderr)
    sys.exit(1)
""")

def run_user_code_subprocess(user_code: str, df_pickle_path: str, timeout: int = 15) -> Tuple[Optional[Any], Optional[str]]:
    tmpdir = tempfile.mkdtemp(prefix="lg_exec_")
    try:
        # 1. Copy pickle to temp for isolation
        work_df_pickle = os.path.join(tmpdir, "df.pkl")
        shutil.copy(df_pickle_path, work_df_pickle)

        # 2. Write the runner script
        script_txt = RUNNER_SCRIPT.format(
            df_pickle=work_df_pickle.replace("\\","\\\\"), # Escape for Windows/Python string
            user_code_repr=repr(user_code)
        )
        script_path = os.path.join(tmpdir, "runner.py")
        with open(script_path, "w", encoding="utf-8") as f:
            f.write(script_txt)

        # 3. Execute
        proc = subprocess.run(
            [sys.executable, script_path],
            cwd=tmpdir,
            capture_output=True,
            text=True,
            timeout=timeout
        )

        # 4. Handle Output
        if proc.returncode == 0:
            result_json_path = os.path.join(tmpdir, "result.json")
            result_val = None
            if os.path.exists(result_json_path):
                with open(result_json_path, "r") as f:
                    data = json.load(f)
                    result_val = data.get("result")
            
            # Check for plot
            plot_saved = False
            # The user code is expected to save to 'outputs.png' in the cwd (tmpdir)
            if os.path.exists(os.path.join(tmpdir, "outputs.png")):
                # Move it to the real output folder
                os.makedirs("output", exist_ok=True)
                shutil.move(os.path.join(tmpdir, "outputs.png"), "output/outputs.png")
                plot_saved = True
            
            return {"result": result_val, "plot_saved": plot_saved}, None
        else:
            return None, proc.stderr

    except subprocess.TimeoutExpired:
        return None, "Execution Timed Out (15s limit)"
    except Exception as e:
        return None, str(e)
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)