"""FoodFresh AI - Streamlit frontend.   Run from this folder:  streamlit run app.py"""
import streamlit as st

import api
import ui
from views import analytics, analyze, auth, buddy, dashboard, history, landing, models_lab, packaged, recipes, settings, alerts

st.set_page_config(page_title="FoodFresh AI — Smarter Food Decisions", page_icon="static/mascot.svg",
                   layout="wide", initial_sidebar_state="auto")
ui.inject_css()

NAV = [  # id, label, material icon, view
    ("dashboard", "Dashboard", "dashboard", dashboard.render),
    ("analyze", "Analyze Food", "search_insights", analyze.render),
    ("packaged", "Packaged Foods", "barcode_scanner", packaged.render),
    ("history", "History", "history", history.render),
    ("alerts", "Expiry Alerts", "notifications_active", alerts.render),
    ("recipes", "Recipe Ideas", "restaurant_menu", recipes.render),
    ("analytics", "Impact Analytics", "insights", analytics.render),
    ("buddy", "FreshoBuddy AI", "eco", buddy.render),
    ("models", "Model Lab", "neurology", models_lab.render),
    ("settings", "Settings", "settings", settings.render),
]
VIEWS = {n[0]: n[3] for n in NAV}

# Links inside the static landing page arrive as ?go=<page>
if "go" in st.query_params:
    st.session_state.page = st.query_params.pop("go")
page = st.session_state.setdefault("page", "landing")
user = st.session_state.get("user")

if not user:
    if page in ("login", "register"):
        auth.render(page)
    elif page == "landing":
        landing.render()
    else:
        st.session_state.after_login = page
        auth.render("login", notice="Please sign in to access your kitchen.")
    st.stop()

if page not in VIEWS:
    page = st.session_state.page = "dashboard"

with st.sidebar:
    ui.html(f'<div class="flex items-center gap-3 pb-4 mb-2 border-b border-surface-container-high">'
            f'<img src="app/static/mascot.svg" class="w-10 h-10 object-contain rounded-xl border border-surface-container-high">'
            f'<div><div class="text-xl font-extrabold text-primary leading-tight">FoodFresh <span class="text-secondary">AI</span></div>'
            f'<div class="text-[11px] font-semibold text-on-surface-variant">Know. Save. Waste Less.</div></div></div>')
    for pid, label, micon, _ in NAV:
        st.button(label, key=f"nav_{pid}", icon=f":material/{micon}:", on_click=ui.go, args=(pid,),
                  type="primary" if pid == page else "secondary", width="stretch")
    ui.html(f'<div class="flex items-center gap-2 p-2 mt-6 rounded-2xl bg-surface border border-surface-container-high">'
            f'{ui.avatar(user, 30)}<div class="text-xs"><div class="font-bold">{ui.escape(user["full_name"])}</div>'
            f'<div class="text-on-surface-variant text-[11px]">{ui.escape(user["email"])}</div></div></div>')
    st.button("Logout", key="nav_logout", icon=":material/logout:", on_click=lambda: st.session_state.clear(), width="stretch")

ui.html(f'<div class="flex items-center justify-between gap-3 pb-3 mb-2">'
        f'<div><div class="text-[11px] font-extrabold tracking-wider text-secondary uppercase">Fresh Intelligence</div>'
        f'<div class="text-xl font-extrabold text-primary">Good day, Chef</div></div>'
        f'<div class="flex items-center gap-3 text-xs font-bold">'
        f'<span class="px-3 py-1 rounded-full bg-surface-container-low border border-surface-container-high">'
        f'<span class="text-secondary">●</span> Pantry Guard Active</span>'
        f'{ui.avatar(user)}<span class="hidden sm:inline">{ui.escape(user["full_name"])}</span></div></div>')

try:
    VIEWS[page]()
except api.ApiError as exc:
    st.error(str(exc))

if page != "buddy" and (user.get("settings") or {}).get("buddy_widget", True):
    st.button("Ask FreshoBuddy", key="buddy_fab", on_click=ui.go, args=("buddy",))
