"""The little the pages share: who is at the bench and which case is open."""

from __future__ import annotations

import streamlit as st

from . import cases, db


@st.cache_resource
def reference_connection():
    return db.reference()


def work_connection():
    if "work_con" not in st.session_state:
        st.session_state.work_con = db.work()
    return st.session_state.work_con


def actor() -> str:
    return st.session_state.get("actor", "")


def actor_box() -> str:
    with st.sidebar:
        name = st.text_input("Signed in as", value=actor(),
                             placeholder="your name, e.g. Dr Ahmed")
        st.session_state.actor = name
    return name


def open_case(case_id: str) -> None:
    st.session_state.case_id = case_id


def current_case(work_con):
    case_id = st.session_state.get("case_id", "")
    return cases.case(work_con, case_id) if case_id else None


def require_case(work_con):
    case = current_case(work_con)
    if not case:
        st.warning("No case is open. Open one from the worklist, or register a new culture.")
        st.page_link("pages/2_Worklist.py", label="Go to the worklist", icon="📋")
        st.stop()
    return case
