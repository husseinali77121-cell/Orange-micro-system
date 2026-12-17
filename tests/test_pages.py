"""The pages themselves, run as Streamlit runs them.

Until the December review not one test imported a page, so every fault that
lived in the interface - a module shadowed by a list, a condition that could
never be true, a value read from a row that was never passed - was invisible to
the suite while the suite reported success. These tests render each page the
way the program does, through the entrypoint, and fail on any exception the
page raises.

They are slower than the rest of the suite: each one starts the app. Run them
alone with:  python3 -m pytest tests/test_pages.py -q
"""

import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from ui import db  # noqa: E402

AppTest = pytest.importorskip("streamlit.testing.v1",
                              reason="streamlit is not installed").AppTest

PAGES = sorted(f for f in os.listdir(os.path.join(ROOT, "pages")) if f.endswith(".py"))


@pytest.fixture(scope="session", autouse=True)
def built():
    """Every page reads the reference database, so build it first."""
    db.ensure_reference()


def _app():
    here = os.getcwd()
    os.chdir(ROOT)                 # st.page_link resolves against the entrypoint
    try:
        return AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=120).run()
    finally:
        os.chdir(here)


def test_there_are_pages_to_test():
    assert len(PAGES) >= 9, f"only {len(PAGES)} pages were found; the glob is wrong"


def test_the_entrypoint_renders():
    at = _app()
    assert not at.exception, [e.value for e in at.exception]


@pytest.mark.parametrize("page", PAGES)
def test_each_page_renders(page):
    """A page that raises on an empty bench raises on a real one."""
    here = os.getcwd()
    os.chdir(ROOT)
    try:
        at = AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=120).run()
        at.switch_page(f"pages/{page}")
        at.run()
    finally:
        os.chdir(here)
    assert not at.exception, f"pages/{page} raised: {[e.value for e in at.exception]}"


def test_no_page_tells_the_bench_that_a_typed_name_is_a_sign_in():
    """B-28: the sidebar field is a label, not a login. It must not be dressed
    as one, because every gate in the program records that name."""
    source = open(os.path.join(ROOT, "ui", "state.py"), encoding="utf-8").read()
    assert 'st.text_input("Signed in as"' not in source, \
        "the sidebar still calls a free text field a sign-in"
    assert "not a sign-in" in source, \
        "the field does not say that nothing checks who typed the name"
