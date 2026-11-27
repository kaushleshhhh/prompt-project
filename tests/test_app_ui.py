"""Integration tests for the Streamlit UI pages, buttons, and workflows."""

from pathlib import Path
import sys

from streamlit.testing.v1 import AppTest

APP_PATH = str(Path(__file__).resolve().parents[1] / "app.py")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_all_pages_render_without_exceptions():
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()
    assert not at.exception

    # Navigate through every page in the sidebar radio
    pages = list(at.sidebar.radio[0].options)
    assert len(pages) == 8

    for page in pages:
        at.sidebar.radio[0].set_value(page).run()
        assert not at.exception, f"Exception on page {page}: {at.exception}"


def test_closure_operations_execution_in_ui():
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()
    at.sidebar.radio[0].set_value("3. Closure Operations").run()
    assert not at.exception

    # Execute each of the 8 closure operations in the UI
    op_select = [sb for sb in at.selectbox if "Select Closure Operation" in sb.label][0]
    for op_name in op_select.options:
        op_select = [sb for sb in at.selectbox if "Select Closure Operation" in sb.label][0]
        op_select.set_value(op_name).run()
        assert not at.exception
        exec_btn = [b for b in at.button if "Execute Operation" in b.label][0]
        exec_btn.click().run()
        assert not at.exception, f"Exception executing {op_name}: {at.exception}"
        assert at.session_state["closure_result"] is not None


def test_builder_and_equivalence_and_quiz():
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()

    # Builder page: generate random DFA & run Minimize DFA
    at.sidebar.radio[0].set_value("2. Automata Builder").run()
    assert not at.exception
    min_btn = [b for b in at.button if "Minimize DFA" in b.label][0]
    min_btn.click().run()
    assert not at.exception

    # Comparison page: run Equivalence check
    at.sidebar.radio[0].set_value("5. Automata Comparison").run()
    assert not at.exception
    eq_btn = [b for b in at.button if "Check Equivalence" in b.label][0]
    eq_btn.click().run()
    assert not at.exception

    # Quiz page: submit form
    at.sidebar.radio[0].set_value("7. Quiz & Practice").run()
    assert not at.exception
    submit_btn = [b for b in at.button if "Grade Quiz" in b.label][0]
    submit_btn.click().run()
    assert not at.exception
