"""Verify `src/dashboard/app.py` works cleanly when executed directly & under Streamlit AppTest."""

from pathlib import Path
import subprocess
import sys

from streamlit.testing.v1 import AppTest

REPO_ROOT = Path(__file__).resolve().parents[2]
APP_PATH = REPO_ROOT / "src" / "dashboard" / "app.py"


def test_direct_script_import_and_streamlit_apptest():
    # Simulates `streamlit run src/dashboard/app.py` across multiple navigation pages
    at = AppTest.from_file(str(APP_PATH), default_timeout=20)
    at.run()
    assert not at.exception, f"Streamlit AppTest raised exception: {at.exception}"
    titles = [t.value for t in at.title]
    assert any("Factory Overview" in t for t in titles)

    # Navigate to Communication Layer Status tab to confirm `src.communication` is live inside Streamlit
    at.sidebar.radio[0].set_value("Communication Layer Status").run()
    assert not at.exception, f"Streamlit AppTest failed on Communication Layer tab: {at.exception}"
    assert any("Communication Layer Registry" in t.value for t in at.title)


def test_script_execution_with_nested_sys_path_resolves_src():
    # Simulates Python running `src/dashboard/app.py` with sys.path[0] == `src/dashboard/`
    # (no editable install assumption; verifies self-healing root path bootstrap in app.py)
    script = (
        f"import runpy, sys; "
        f"sys.path = [p for p in sys.path if p != '' and p != {str(REPO_ROOT)!r}]; "
        f"sys.path.insert(0, {str(APP_PATH.parent)!r}); "
        f"ns = runpy.run_path({str(APP_PATH)!r}); "
        f"assert ns['create_app']() is not None"
    )
    proc = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, check=False)
    assert proc.returncode == 0, proc.stderr
