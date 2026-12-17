"""Scientific review: what still waits on a signature, and the one button that
signs a whole layer.

Two things this page will not do. It will not sign a row whose needs_decision
flag is 1, because that row waits on a fact nobody in this project owns and a
blanket approval would bury the question. And it does not sign on anybody's
behalf: the name typed here is written into every audit row, so it must be the
name of the person pressing the button."""

from __future__ import annotations

import subprocess
import sys
from datetime import date

import streamlit as st

from db import approve_rows
from ui import db, state, theme

theme.page("Review and approval", "✅")
ref = state.reference_connection()
state.actor_box()
theme.header("Scientific review", "Approving a row means vouching for it, so it is signed by name")

LAYERS = {
    "Specimen management": ("specimen", "v_pending_scientific_review"),
    "Culture workflow": ("culture", "v_pending_culture_review"),
    "Identification": ("identification", "v_pending_identification_review"),
    "AST intelligence": ("ast", "v_pending_ast_review"),
    "QC and reporting": ("qc", "v_pending_qc_review"),
}

cols = st.columns(len(LAYERS))
for col, (title, (layer, view)) in zip(cols, LAYERS.items()):
    counts = approve_rows.layer_counts(layer)
    theme.kpi(col, title, sum(c["unsigned"] for c in counts), "#FFF0E2")

st.info("The database is compiled from the CSV files in `data/`. Approving writes the "
        "signature into those files and one row into `data/rule_audit.csv`, then rebuilds "
        "the database. If this program is running on a hosted server, commit the changed "
        "CSV files afterwards or the signature lives only on that server.")

choice = st.selectbox("Layer", list(LAYERS))
layer, view = LAYERS[choice]
counts = approve_rows.layer_counts(layer)
st.dataframe([{"Table": c["table"], "Rows": c["total"], "Signed": c["signed"],
               "Waiting for a signature": c["unsigned"],
               "Waiting on a fact": c["needs_decision"]} for c in counts],
             use_container_width=True, hide_index=True)

pending = db.rows(ref, f"SELECT * FROM {view} LIMIT 3000")
decisions = [p for p in pending if p["needs_decision"] == 1]
if decisions:
    st.warning(f"{len(decisions)} rows carry a question rather than waiting for a signature. "
               f"They are never approved in bulk.")
    with st.expander("Show the questions"):
        st.dataframe(decisions, use_container_width=True, hide_index=True)
with st.expander(f"Show the {len(pending) - len(decisions)} rows waiting for a signature"):
    st.dataframe([p for p in pending if p["needs_decision"] != 1],
                 use_container_width=True, hide_index=True)

st.divider()
name = st.text_input("Approved by", value=state.actor(),
                     placeholder="Hussein (scientific officer)")
when = st.date_input("Approval date", value=date.today())
confirm = st.checkbox(f"I have reviewed the {choice} rows and I approve them as conforming "
                      f"to the current guidelines")

c1, c2 = st.columns([1, 3])
if c1.button("Approve this layer", type="primary", disabled=not (name.strip() and confirm)):
    total = 0
    for c in counts:
        total += approve_rows.approve_table(c["table"], name.strip(), when.isoformat())
    result = subprocess.run([sys.executable, "db/build_db.py"], capture_output=True, text=True)
    st.success(f"{total} rows approved by {name} on {when.isoformat()}, "
               f"one audit row written for each.")
    st.code(result.stdout[-1500:] or result.stderr[-1500:])
    st.cache_resource.clear()

with c2.expander("Withdraw the approval of this layer"):
    st.caption("Withdrawing is itself an act on the record: the signature it reverses "
               "stays in the audit file and the withdrawal is written beside it.")
    why = st.text_input("Why is the approval being withdrawn?",
                        placeholder="e.g. the CLSI table this layer was signed against "
                                    "has been superseded")
    sure = st.checkbox(f"I am withdrawing my approval of the {choice} rows, in my own name")
    if st.button("Withdraw the approval", type="secondary",
                 disabled=not (name.strip() and why.strip() and sure)):
        try:
            cleared = sum(approve_rows.revoke_table(c["table"], name.strip(),
                                                   when.isoformat(), why.strip())
                          for c in counts)
        except ValueError as exc:
            st.error(str(exc))
        else:
            subprocess.run([sys.executable, "db/build_db.py"], capture_output=True, text=True)
            st.warning(f"{cleared} signatures withdrawn by {name}. Each one is recorded; "
                       f"nothing was removed from the audit file.")
            st.cache_resource.clear()
