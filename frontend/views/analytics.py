import plotly.graph_objects as go
import streamlit as st

import api
import ui
from views.common import roadmap_cards


def style(fig):
    fig.update_layout(height=300, margin=dict(l=10, r=10, t=10, b=10), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font_family="Plus Jakarta Sans")
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def render():
    ui.heading("🌱 Food-Waste Impact Analytics", "Metrics calculated from your recorded consumption and waste actions.")
    d = api.get("/api/analytics")
    if not d["consumed"] + d["wasted"]:
        ui.empty("🌱", "No Food-Waste Activity Recorded Yet", "Mark items as eaten or wasted and your statistics appear here.")
        items = api.get("/api/eat-first")
        if items:
            roadmap_cards(items[:6], "stat")
        return
    ui.stats([ui.stat("Food Saved Before Expiry", f'{d["saved"]} items', f'{d["save_rate"]}% save rate', "text-secondary"),
              ui.stat("Waste Prevented", f'{d["kg"]} kg', "Avoided landfill mass"),
              ui.stat("CO₂e Avoided", f'{d["co2_kg"]} kg', "Greenhouse footprint", "text-secondary"),
              ui.stat("Water Conserved", f'{d["water_l"]} L', "Embedded agricultural water")])
    a, b = st.columns(2)
    with a, ui.card("donut"):
        st.markdown("**Stewardship: consumed vs wasted**")
        style(go.Figure(go.Pie(labels=["Consumed", "Wasted"], values=[d["consumed"], d["wasted"]], hole=.65,
                               marker_colors=["#006e1c", "#ba1a1a"])))
    with b, ui.card("daily"):
        st.markdown("**Daily activity**")
        days = list(d["daily"])
        fig = go.Figure([go.Bar(name=k.title(), x=days, y=[d["daily"][x][k] for x in days], marker_color=c)
                         for k, c in (("consumed", "#006e1c"), ("wasted", "#ba1a1a"))])
        fig.update_layout(barmode="stack", xaxis_type="category")
        style(fig)
    st.caption("Illustrative estimates from published life-cycle benchmarks (Poore & Nemecek 2018; FAO), not measurements.")
