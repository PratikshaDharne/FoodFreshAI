import streamlit as st

import api
import ui

FEATURES = [("🌿", "Visual Freshness Scoring", "A TensorFlow CNN evaluates visible skin condition."),
            ("🥇", "Eat First Priority Engine", "Never let ripe tomatoes or bananas slip past their culinary peak."),
            ("🌱", "FreshoBuddy Assistant", "Storage advice, ethylene guides and quick rescue tips.")]


def brand_panel():
    rows = "".join(f'<div class="flex gap-3 p-3 rounded-2xl bg-white/10 border border-white/15"><span>{e}</span>'
                   f'<div><div class="text-xs font-bold">{t}</div><div class="text-xs opacity-80">{d}</div></div></div>'
                   for e, t, d in FEATURES)
    ui.html(f'<div class="auth-brand bg-primary text-white p-10 flex flex-col gap-10" style="min-height:40rem">'
            f'<div class="flex items-center gap-3"><img src="app/static/mascot.svg" class="w-10 h-10 rounded-xl bg-white/10">'
            f'<div><div class="text-lg font-extrabold">FoodFresh <span class="text-secondary-container">AI</span></div>'
            f'<div class="text-[11px] opacity-80">Know. Save. Waste Less.</div></div></div>'
            f'<div class="text-2xl font-extrabold leading-tight">Smarter food habits start right here on your kitchen counter.</div>'
            f'<div class="flex flex-col gap-4">{rows}</div>'
            f'<div class="text-[11px] italic opacity-60 mt-auto">"A mindful kitchen begins with conscious food decisions."</div></div>')


def finish(response):
    st.session_state.token, st.session_state.user = response["token"], response["user"]
    st.session_state.page = st.session_state.pop("after_login", "dashboard")
    st.rerun()


def render(mode: str, notice: str = ""):
    with st.container(key="auth_shell"):
        left, right = st.columns([5, 7])
        with left:
            brand_panel()
        with right, st.container(key="auth_form"):
            ui.nav_button("← Back to Home", "landing", "back_home")
            login = mode == "login"
            ui.heading("Welcome back, Chef" if login else "Create Kitchen Account",
                       "Sign in to manage your freshness logs and Eat First priorities." if login
                       else "Start tracking freshness and organising your Eat First roadmap.")
            if notice:
                st.info(notice)
            with st.form(mode):
                name = "" if login else st.text_input("Full Name / Kitchen Title", placeholder="Enter your name")
                email = st.text_input("Email Address", placeholder="Enter your email address")
                password = st.text_input("Password", type="password",
                                         placeholder="Your password" if login else "At least 8 characters")
                confirm = password if login else st.text_input("Confirm Password", type="password")
                sent = st.form_submit_button("Sign In to Kitchen →" if login else "Create My Account",
                                             type="primary", width="stretch")
            if sent:
                if password != confirm:
                    st.error("Passwords do not match.")
                else:
                    body = {"email": email, "password": password}
                    if not login:
                        body["full_name"] = name
                    try:
                        finish(api.post(f"/api/auth/{mode}", json=body))
                    except api.ApiError as exc:
                        st.error(str(exc))
            ui.nav_button("Create your kitchen account" if login else "Already have an account? Sign in",
                          "register" if login else "login", "switch_auth", width="stretch")
