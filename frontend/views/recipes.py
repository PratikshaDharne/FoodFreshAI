import streamlit as st

import api
import ui

BADGE = {"use_soon": ("USE SOON 🔥", "bg-amber-100 text-amber-800"), "best_match": ("BEST MATCH ⭐", "bg-secondary-container text-primary"),
         "quick": ("QUICK ⚡", "bg-surface-container text-primary"), "idea": ("IDEA 💡", "bg-surface-container text-primary")}


def render():
    ui.heading("🍳 Recipe Recommendations", "Recipes matched to your live pantry, featuring Indian dishes and global favourites.")
    recipes = api.get("/api/recipes")
    items = api.get("/api/eat-first")
    ui.stats([ui.stat("Pantry Items", f"{len(items)} items"),
              ui.stat("Expiring Soon", f'{sum(i["priority"]["rank"] >= 3 for i in items)} items', colour="text-rose-800"),
              ui.stat("Indian Recipes 🇮🇳", f'{sum(r.get("cuisine") == "Indian" for r in recipes)} dishes', colour="text-amber-800"),
              ui.stat("Total Recipes", f"{len(recipes)} recipes", colour="text-secondary")])
    tabs = {"All Recipes": lambda r: True, "Indian 🇮🇳": lambda r: r.get("cuisine") == "Indian",
            "Best Match ⭐": lambda r: r["category"] == "best_match", "Use Soon 🔥": lambda r: r["urgent"],
            "Quick ⚡": lambda r: r["prep_time_minutes"] <= 15}
    choice = st.radio("Filter", list(tabs), horizontal=True, label_visibility="collapsed")
    columns = st.columns(3)
    for n, r in enumerate([r for r in recipes if tabs[choice](r)]):
        label, style = BADGE[r["category"]]
        with columns[n % 3], ui.card(f"rec{r['id']}"):
            ui.html(f'<div class="h-32 rounded-2xl bg-surface-container flex items-center justify-center" style="font-size:3rem">{r["image_emoji"]}</div>'
                    f'<div class="flex justify-between gap-2 mt-3"><span class="text-sm font-bold text-primary truncate">{r["name"]}</span>'
                    f'<span class="px-2 py-1 rounded-full text-[10px] font-bold shrink-0 {style}">{label}</span></div>'
                    f'<div class="text-[11px] mt-2"><span class="px-2 py-1 rounded-full bg-primary text-white font-bold">{r["match_percent"]}% Match</span> · ⏱ {r["prep_time_minutes"]} min</div>')
            with st.expander("View Recipe"):
                st.caption(r["reason"])
                st.markdown("**Ingredients:** " + ", ".join(("✅ " if i in r["matched"] else "▫️ ") + i for i in r["required_ingredients"]))
                st.markdown("\n".join(f"{i}. {s}" for i, s in enumerate(r["steps"], 1)))
            st.link_button("▶ Watch Video", r["youtube_url"], width="stretch")
