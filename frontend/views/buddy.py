import streamlit as st

import api
import ui

QUICK = ["How should I store apples?", "What should I eat first?", "Suggest a recipe", "What do I have in my pantry?"]


def send(message):
    api.post("/api/chat", json={"message": message})


def render():
    ui.heading("FreshoBuddy AI", "Your food companion for storage, freshness, recipes and reducing waste.")
    with ui.card("chat"):
        with st.container(height=420, border=False):
            st.chat_message("assistant", avatar=ui.data_uri("mascot.svg")).write(
                "Hi! I can help with food storage, shelf life, recipes and what to eat first.")
            for message in api.get("/api/chat"):
                st.chat_message(message["role"], avatar=ui.data_uri("mascot.svg") if message["role"] == "assistant" else "🧑‍🍳").markdown(message["content"])
        for column, question in zip(st.columns(len(QUICK)), QUICK):
            column.button(question, key=f"q{question}", on_click=send, args=(question,), width="stretch")
        draft = st.session_state.pop("draft", None)
        typed = st.chat_input("Ask about food storage, freshness, or zero-waste recipes…")
        if typed or draft:
            send(typed or draft)
            st.rerun()
    st.button("Clear conversation", on_click=lambda: api.call("DELETE", "/api/chat"))
