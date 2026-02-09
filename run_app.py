"""Run Streamlit app. Sets PYTHONPATH so kpr_tools is importable without pip install."""
import os
import sys
from pathlib import Path

project_root = Path(__file__).resolve().parent
src_path = str(project_root / "src")
# Ensure subprocess (streamlit reruns) inherits path
existing = os.environ.get("PYTHONPATH", "")
os.environ["PYTHONPATH"] = f"{src_path}{os.pathsep}{existing}" if existing else src_path
sys.path.insert(0, src_path)

if __name__ == "__main__":
    import streamlit.web.cli as stcli

    sys.argv = ["streamlit", "run", str(project_root / "app" / "streamlit_app.py")]
    stcli.main()
