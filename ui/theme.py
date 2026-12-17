"""Look and feel, and the few shared pieces of layout the pages reuse."""

from __future__ import annotations

import streamlit as st

ORANGE = "#F26322"
NAVY = "#12294A"
STEPS = [
    ("received", "Specimen received"),
    ("plated", "Inoculation"),
    ("reading", "Incubation and reading"),
    ("identification", "Identification"),
    ("ast", "AST"),
    ("reported", "Report"),
]

CSS = f"""
<style>
  .stApp {{ background: #F4F6FA; }}
  section[data-testid="stSidebar"] {{ background: {NAVY}; }}
  section[data-testid="stSidebar"] * {{ color: #E8EEF7 !important; }}
  section[data-testid="stSidebar"] a {{ border-radius: 8px; }}
  .om-head {{
      background: linear-gradient(90deg, {NAVY} 0%, #1D3C66 60%, #27508A 100%);
      color: #fff; padding: 18px 24px; border-radius: 14px; margin-bottom: 18px;
  }}
  .om-head h1 {{ font-size: 1.55rem; margin: 0; color: #fff; }}
  .om-head .sub {{ color: #C8D8EE; font-size: .92rem; margin-top: 4px; }}
  .om-head .tag {{ float: right; font-style: italic; color: #FFD9C6; }}
  .om-card {{
      background: #fff; border-radius: 14px; padding: 16px 18px;
      box-shadow: 0 1px 3px rgba(18,41,74,.10); border: 1px solid #E6EBF3;
      margin-bottom: 14px;
  }}
  .om-kpi {{ border-radius: 14px; padding: 14px 18px; margin-bottom: 10px; }}
  .om-kpi .n {{ font-size: 1.9rem; font-weight: 700; line-height: 1.1; }}
  .om-kpi .l {{ font-size: .86rem; opacity: .85; }}
  .om-step {{ display: inline-block; text-align: center; width: 15.5%; font-size: .78rem; }}
  .om-dot {{
      width: 34px; height: 34px; line-height: 34px; border-radius: 50%;
      margin: 0 auto 6px; color: #fff; font-weight: 700;
  }}
  .om-done .om-dot {{ background: #22A06B; }}
  .om-now  .om-dot {{ background: #1E7BE8; box-shadow: 0 0 0 4px #D6E7FB; }}
  .om-next .om-dot {{ background: #C3CBD6; }}
  .om-badge {{
      display: inline-block; padding: 2px 10px; border-radius: 999px;
      font-size: .78rem; font-weight: 600;
  }}
  .b-S {{ background:#DCF5E8; color:#17724B; }}
  .b-R {{ background:#FDE2E0; color:#A3251C; }}
  .b-I {{ background:#FFF0D6; color:#8A5B00; }}
  .b-u {{ background:#ECEFF4; color:#55606E; }}
  div[data-testid="stMetricValue"] {{ color: {NAVY}; }}
  .stButton>button[kind="primary"] {{ background: {ORANGE}; border-color: {ORANGE}; }}
</style>
"""


def page(title: str, icon: str = "🧫") -> None:
    st.set_page_config(page_title=f"{title} · Orange Micro", page_icon=icon,
                       layout="wide", initial_sidebar_state="expanded")
    st.markdown(CSS, unsafe_allow_html=True)


def header(title: str, subtitle: str = "", tag: str = "Quality in microbiology, for better patient care") -> None:
    st.markdown(
        f'<div class="om-head"><span class="tag">{tag}</span>'
        f'<h1>{title}</h1><div class="sub">{subtitle}</div></div>',
        unsafe_allow_html=True)


def kpi(col, label: str, value, background: str, colour: str = NAVY) -> None:
    col.markdown(
        f'<div class="om-kpi" style="background:{background};color:{colour}">'
        f'<div class="n">{value}</div><div class="l">{label}</div></div>',
        unsafe_allow_html=True)


def stepper(status: str) -> None:
    order = [s for s, _ in STEPS]
    here = order.index(status) if status in order else 0
    html = ['<div class="om-card">']
    for i, (key, label) in enumerate(STEPS):
        cls = "om-done" if i < here else ("om-now" if i == here else "om-next")
        mark = "✓" if i < here else str(i + 1)
        html.append(f'<div class="om-step {cls}"><div class="om-dot">{mark}</div>{label}</div>')
    html.append("</div>")
    st.markdown("".join(html), unsafe_allow_html=True)


def category_badge(category: str) -> str:
    key = {"S": "S", "R": "R"}.get(category, "I" if category.startswith("I") or
                                   category == "SDD" else "u")
    return f'<span class="om-badge b-{key}">{category}</span>'


def sidebar_case(case: dict | None) -> None:
    with st.sidebar:
        st.markdown("### Orange Micro")
        st.caption("Smarter decisions, safer care")
        if case:
            st.success(f"Open case\n\n**{case['accession']}**\n\n{case.get('specimen_name','')}")
        else:
            st.info("No case open. Open one from the worklist.")
