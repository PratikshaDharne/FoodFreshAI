from pathlib import Path

import streamlit as st

PAGE = (Path(__file__).parent / "landing.html").read_text(encoding="utf-8")


def render():
    st.html("<style>[data-testid='stMainBlockContainer']{max-width:100%;padding:0}</style>")
    st.html(f'<div class="ff">{PAGE}</div>')
