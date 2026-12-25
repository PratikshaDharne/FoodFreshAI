import streamlit as st

import api
import ui


def save(**body):
    st.session_state.user = api.call("PATCH", "/api/auth/me", json=body)


def render():
    user = st.session_state.user
    ui.heading("Settings", "Manage your kitchen profile.")
    ui.html(f'<div class="flex items-center gap-4 p-5 rounded-3xl bg-white border border-surface-container-high">{ui.avatar(user, 56)}'
            f'<div><div class="text-base font-extrabold text-primary">{ui.escape(user["full_name"])}</div>'
            f'<div class="text-xs text-on-surface-variant">{ui.escape(user["email"])}</div></div></div>')
    with st.form("profile"):
        name = st.text_input("Display Name", user["full_name"])
        buddy = st.checkbox("Show the FreshoBuddy floating button", (user.get("settings") or {}).get("buddy_widget", True))
        if st.form_submit_button("Save Profile Changes", type="primary"):
            save(full_name=name, settings={"buddy_widget": buddy})
            st.rerun()
    catalog = ui.avatar_catalog()
    with ui.card("avatars"):
        st.markdown("**Choose your companion avatar** (36 characters)")
        groups = {c["id"]: c.get("name") or c.get("label") or c["id"] for c in catalog["categories"]}
        members = {g: [a for a in catalog["avatars"] if a.get("category") == g] for g in groups}
        groups = {g: n for g, n in groups.items() if members[g]}
        for tab, gid in zip(st.tabs(list(groups.values())), groups):
            with tab:
                for column, a in zip(st.columns(6), members[gid]):
                    column.image(str(ui.STATIC / "avatars" / f"{a['id']}.svg"), width=72)
                    column.button(a.get("name", a["id"]), key=f"av{a['id']}", on_click=save,
                                  kwargs={"avatar_id": a["id"]}, width="stretch",
                                  type="primary" if user.get("avatar_id") == a["id"] else "secondary")
