import streamlit as st

import api
import ui


def outcome(item_id: int, result: str):
    api.post(f"/api/pantry/{item_id}/outcome", json={"outcome": result})
    st.toast("Saved. Nice work rescuing food! 🌿" if result == "consumed" else "Logged as wasted.")


def roadmap_cards(items: list[dict], prefix: str):
    columns = st.columns(3)
    for i, item in enumerate(items):
        rank = item["priority"]
        with columns[i % 3], ui.card(f"{prefix}{item['id']}"):
            ui.html(f'<span class="px-3 py-1 rounded-full text-xs font-bold {ui.TIER_STYLE[rank["tier"]]}">{rank["badge"]}</span>'
                    f'<div class="flex items-center gap-3 mt-3">{ui.thumb(item, "w-12 h-12 rounded-xl shrink-0")}'
                    f'<div><div class="text-sm font-bold text-primary">{ui.escape(item["food_name"])}</div>'
                    f'<div class="text-[11px] text-on-surface-variant">{item["freshness_label"] or "Not scanned"} · {item["storage"]}</div></div></div>'
                    f'<p class="text-xs text-on-surface-variant mt-3 leading-relaxed">{rank["reason"]}</p>')
            a, b = st.columns(2)
            a.button("Mark Eaten ✓", key=f"{prefix}eat{item['id']}", on_click=outcome,
                     args=(item["id"], "consumed"), width="stretch")
            b.button("Wasted", key=f"{prefix}bin{item['id']}", on_click=outcome,
                     args=(item["id"], "wasted"), width="stretch")
