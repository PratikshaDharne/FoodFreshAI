import streamlit as st

import api
import ui
from views.common import roadmap_cards

ACTIONS = [("search_insights", "Analyze Fresh Food", "Upload a photo to evaluate quality & condition.", "analyze"),
           ("barcode_scanner", "Packaged Food", "Scan barcodes or labels for expiry tracking.", "packaged"),
           ("balance", "Eat First Alerts", "See which items need attention first.", "alerts"),
           ("history", "View Pantry History", "Inspect past scans, storage advice, and logs.", "history")]


def render():
    user = st.session_state.user
    with st.container(key="hero"):
        ui.html(f'<div class="flex items-center gap-3"><span class="flex items-center gap-2 px-2 py-1 rounded-full bg-white/10 text-xs font-bold">'
                f'{ui.avatar(user, 26)}Chef {ui.escape(user["full_name"])}</span>'
                f'<span class="px-3 py-1 rounded-full bg-white/10 text-xs font-bold text-secondary-container">● Pantry Vision Active</span></div>'
                f'<h1 class="text-4xl font-extrabold mt-5">What’s on your counter today?</h1>'
                f'<p class="text-base opacity-80 mt-3 max-w-xl">Take a quick scan to uncover freshness windows and prioritize what to eat first. Reduce avoidable waste with a single snap.</p>')
        a, b, _ = st.columns([2, 2, 5])
        with a:
            ui.nav_button("Analyze Food", "analyze", "hero_analyze", type="primary", icon=":material/photo_camera:", width="stretch")
        with b:
            ui.nav_button("Ask FreshoBuddy", "buddy", "hero_buddy", icon=":material/eco:", width="stretch")

    for column, (micon, title, text, page) in zip(st.columns(4), ACTIONS):
        with column, ui.card(f"action_{page}"):
            ui.html(f'<div style="min-height:8.5rem"><div class="w-11 h-11 rounded-2xl bg-surface-container-low flex items-center justify-center">{ui.icon(micon, "text-2xl")}</div>'
                    f'<div class="text-base font-bold text-primary mt-4">{title}</div><p class="text-xs text-on-surface-variant mt-1">{text}</p></div>')
            ui.nav_button("Open →", page, f"open_{page}", width="stretch")

    items = api.get("/api/eat-first")
    data = api.get("/api/analytics")
    total = len(items) + data["consumed"]
    done = round(100 * data["consumed"] / total) if total else 0
    ui.html(f'<div class="flex flex-wrap items-end justify-between gap-3 mt-4">'
            f'<div><h2 class="text-xl font-extrabold text-primary">🥇 Eat First Roadmap <span class="px-3 py-1 rounded-full bg-tertiary-fixed text-xs">Priority Engine</span></h2>'
            f'<p class="text-xs text-on-surface-variant">Foods ranked by estimated urgency to help you prevent kitchen waste today.</p></div>'
            f'<div class="px-4 py-2 rounded-2xl bg-surface-container-low text-xs font-bold">{data["consumed"]} of {total} foods taken care of · <span class="text-secondary">{done}%</span></div></div>')
    if items:
        roadmap_cards(items[:6], "dash")
    else:
        ui.empty("🧺", "Your pantry is empty", "Analyze a food photo and save it to build your Eat First roadmap.")

    cells = [ui.stat("Food Saved Before Expiry", f'{data["saved"]} items', f'{data["save_rate"]}% save rate', "text-secondary"),
             ui.stat("Waste Prevented", f'{data["kg"]} kg', "Avoided landfill mass"),
             ui.stat("CO₂e Avoided", f'{data["co2_kg"]} kg', "Greenhouse footprint", "text-secondary"),
             ui.stat("Water Conserved", f'{data["water_l"]} L', "Embedded agricultural water")]
    ui.html(f'<div class="p-6 rounded-3xl bg-surface-container-low border border-surface-container-high mt-4">'
            f'<h2 class="text-lg font-extrabold text-primary">📈 Food-Waste Impact & Sustainability</h2>'
            f'<p class="text-xs text-on-surface-variant mb-4">Estimates computed from your pantry activity.</p>'
            f'<div class="grid grid-cols-2 lg:grid-cols-4 gap-3">{"".join(cells)}</div></div>')
    ui.nav_button("Open Full Analytics →", "analytics", "full_analytics")

    scans = [i for i in api.get("/api/pantry") if i["source"] == "scan"][:3]
    if scans:
        ui.html('<h2 class="text-xl font-extrabold text-primary mt-4">Recent Analyses</h2>'
                '<p class="text-xs text-on-surface-variant">Last inspected food items on your counter.</p>')
        for column, item in zip(st.columns(3), scans):
            with column, ui.card(f"recent{item['id']}"):
                ui.html(f'{ui.thumb(item, "w-full h-36 rounded-2xl")}<div class="flex justify-between gap-2 mt-3">'
                        f'<span class="text-sm font-bold text-primary">{ui.escape(item["food_name"])}</span>'
                        f'<span class="px-2 py-1 rounded-full bg-secondary-container text-[10px] font-bold">{item["freshness_label"]} · {item["freshness_score"] or 0:.0f}%</span></div>')
    ui.html('<div class="flex items-center gap-4 p-5 rounded-3xl bg-surface-container-low border border-surface-container-high mt-4">'
            '<img src="app/static/mascot.svg" class="w-12 h-12"><div><div class="text-[11px] font-extrabold text-secondary">PANTRY TIP • Storage Guidance</div>'
            '<div class="text-sm font-semibold">Store ethylene-sensitive produce in the crisper drawer away from ripe fruits to prolong freshness!</div></div></div>')
