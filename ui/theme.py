"""Look and feel, and the few shared pieces of layout the pages reuse."""

from __future__ import annotations

import html

import streamlit as st

ORANGE = "#F26322"
NAVY = "#12294A"
# One colour identity per page: (accent, deep, soft). The accent colours the
# header, headings, buttons and focus rings; deep is the header's dark end; soft
# is the tint behind cards and the sidebar's active link. Green, amber and red are
# kept for results (S / I / R) and alerts, so no page uses them as its identity.
PALETTES = {
    "Dashboard":           ("#F26322", "#12294A", "#FFF0E2"),
    "New culture":         ("#0EA5E9", "#0B5C8A", "#E1F3FD"),
    "Worklist":            ("#2F6FDE", "#1B3F8F", "#E4ECFB"),
    "Identification":      ("#7A4FD6", "#44298F", "#EEE7FB"),
    "AST":                 ("#0F8B8D", "#095759", "#DDF2F2"),
    "Report":              ("#3D5A99", "#1F3366", "#E6ECF8"),
    "QC":                  ("#C27C0E", "#7A4D05", "#FDF1D8"),
    "Release":             ("#4F46E5", "#2B2594", "#E8E7FD"),
    "Reference":           ("#5B6B80", "#2F3B4A", "#ECEFF4"),
    "Review and approval": ("#C2417C", "#7A2250", "#FBE6F0"),
}
DEFAULT_PALETTE = PALETTES["Dashboard"]

STEPS = [
    ("received", "Specimen received"),
    ("plated", "Inoculation"),
    ("reading", "Incubation and reading"),
    ("identification", "Identification"),
    ("ast", "AST"),
    ("reported", "Report"),
]

def build_css(accent: str, deep: str, soft: str) -> str:
    return f"""
<style>
  :root {{ --om-accent: {accent}; --om-deep: {deep}; --om-soft: {soft}; --om-navy: {NAVY}; }}
  .stApp {{ background: #F4F6FA; }}
  section[data-testid="stSidebar"] {{ background: {NAVY}; }}
  section[data-testid="stSidebar"] * {{ color: #E8EEF7 !important; }}
  section[data-testid="stSidebar"] a {{ border-radius: 8px; }}
  .om-head {{
      background: linear-gradient(100deg, {deep} 0%, {accent} 140%);
      border-bottom: 4px solid rgba(255,255,255,.35);
      color: #fff; padding: 18px 24px; border-radius: 14px; margin-bottom: 18px;
  }}
  .om-head h1 {{ font-size: 1.55rem; margin: 0; color: #fff; }}
  .om-head .sub {{ color: rgba(255,255,255,.82); font-size: .92rem; margin-top: 4px; }}
  .om-head .tag {{ float: right; font-style: italic; color: rgba(255,255,255,.75); }}
  .om-card {{
      background: #fff; border-radius: 14px; padding: 16px 18px;
      box-shadow: 0 1px 3px rgba(18,41,74,.10); border: 1px solid #E6EBF3;
      margin-bottom: 14px; border-top: 3px solid {accent};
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
  .om-now  .om-dot {{ background: {accent}; box-shadow: 0 0 0 4px {soft}; }}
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
  .stButton>button[kind="primary"], .stFormSubmitButton>button[kind="primary"] {{
      background: {accent}; border-color: {accent}; color: #fff; }}
  .stButton>button[kind="primary"]:hover {{ background: {deep}; border-color: {deep}; }}
  .stButton>button:focus-visible, input:focus, textarea:focus {{
      outline: 2px solid {accent} !important; outline-offset: 1px; }}
  /* section headings carry the page colour */
  .stApp h4, .stApp h5 {{ color: {deep}; border-left: 4px solid {accent};
      padding-left: 10px; margin-top: 1.1rem; }}
  .stApp h3 {{ color: {NAVY}; }}
  details[data-testid="stExpander"] {{ border: 1px solid {soft}; border-radius: 12px;
      background: #fff; }}
  details[data-testid="stExpander"] summary:hover {{ background: {soft}; border-radius: 12px; }}
  div[data-baseweb="tab-highlight"] {{ background-color: {accent} !important; }}
  button[data-baseweb="tab"][aria-selected="true"] {{ color: {accent} !important; }}
  .stProgress > div > div > div {{ background-color: {accent}; }}
  a[data-testid="stPageLink-NavLink"] {{ border-radius: 8px; }}
  a[data-testid="stPageLink-NavLink"]:hover {{ background: {soft}; }}
  /* sidebar: the current page is lit in its own colour */
  section[data-testid="stSidebar"] a[aria-current="page"] {{
      background: {accent}; border-radius: 8px; }}
  section[data-testid="stSidebar"] a[aria-current="page"] * {{ color: #fff !important; font-weight: 600; }}
  section[data-testid="stSidebar"] a:hover {{ background: rgba(255,255,255,.10); }}
  .om-brand {{ display:flex; align-items:center; gap:10px; padding:6px 0 10px;
      border-bottom: 3px solid {accent}; margin-bottom: 10px; }}
  .om-brand .dot {{ width:34px; height:34px; border-radius:10px; background:{accent};
      display:flex; align-items:center; justify-content:center; font-size:1.2rem; }}
  .om-brand .t {{ font-weight:700; line-height:1.1; color:#fff; }}
  .om-brand .s {{ font-size:.74rem; opacity:.75; }}
  /* S / I / R and other result chips keep their meaning on every page */
  .om-badge {{ letter-spacing:.02em; }}
  @media (max-width: 640px) {{
      .om-head {{ padding: 14px 16px; }} .om-head .tag {{ display:none; }}
      .om-step {{ width: 31%; }} }}
</style>
"""


def page(title: str, icon: str = "🧫") -> None:
    st.set_page_config(page_title=f"{title} · Orange Micro", page_icon=icon,
                       layout="wide", initial_sidebar_state="expanded")
    st.markdown(build_css(*PALETTES.get(title, DEFAULT_PALETTE)), unsafe_allow_html=True)


def table(data) -> None:
    """A full-width table without the index column.

    st.dataframe(use_container_width=True) is deprecated in current Streamlit in
    favour of width="stretch", and requirements.txt does not pin a version, so a
    fresh install gets the new API while an old one only knows the old. One
    place tries the new form and falls back to the old.
    """
    try:
        st.dataframe(data, width="stretch", hide_index=True)
    except Exception:  # noqa: BLE001 - an older Streamlit rejects width="stretch"
        st.dataframe(data, use_container_width=True, hide_index=True)


def header(title: str, subtitle: str = "", tag: str = "Quality in microbiology, for better patient care") -> None:
    # Escaped: the welcome line on the dashboard carries the name typed into the
    # sidebar, and this is rendered with unsafe_allow_html.
    title, subtitle, tag = html.escape(str(title)), html.escape(str(subtitle)), html.escape(str(tag))
    st.markdown(
        f'<div class="om-head"><span class="tag">{tag}</span>'
        f'<h1>{title}</h1><div class="sub">{subtitle}</div></div>',
        unsafe_allow_html=True)


def kpi(col, label: str, value, background: str, colour: str = NAVY) -> None:
    col.markdown(
        f'<div class="om-kpi" style="background:{background};color:{colour}">'
        f'<div class="n">{html.escape(str(value))}</div>'
        f'<div class="l">{html.escape(str(label))}</div></div>',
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
    return f'<span class="om-badge b-{key}">{html.escape(category)}</span>'


def sidebar_case(case: dict | None) -> None:
    with st.sidebar:
        st.markdown('<div class="om-brand"><div class="dot">🧫</div><div>'
                    '<div class="t">Orange Micro</div>'
                    '<div class="s">Smarter decisions, safer care</div></div></div>',
                    unsafe_allow_html=True)
        if case:
            st.success(f"Open case\n\n**{case['accession']}**\n\n{case.get('specimen_name','')}")
        else:
            st.info("No case open. Open one from the worklist.")
