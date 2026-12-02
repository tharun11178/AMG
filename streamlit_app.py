"""Optional repository-root Streamlit entry point delegating to src/dashboard/app.py."""

from src.dashboard.streamlit_ui import render_streamlit_dashboard

if __name__ == "__main__":
    render_streamlit_dashboard()
