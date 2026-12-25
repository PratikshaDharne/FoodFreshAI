import csv
import io

import streamlit as st

import api
import ui
from views.common import outcome


def delete(item_id):
    api.call("DELETE", f"/api/pantry/{item_id}")


def render():
    ui.heading("Analysis History", "Your scans and pantry items, with storage details and outcomes.")
    items = api.get("/api/pantry")
    a, b = st.columns([2, 3])
    query = a.text_input("Search", placeholder="Search food…").lower()
    status = b.radio("Show", ["all", "active", "consumed", "wasted"], horizontal=True, format_func=str.title)
    shown = [i for i in items if query in i["food_name"].lower() and status in ("all", i["status"])]
    if not shown:
        ui.empty("🗂️", "Nothing here yet", "Saved scans and packaged items will appear here.")
        return
    out = io.StringIO()
    writer = csv.writer(out)
    fields = ["food_name", "source", "storage", "purchase_date", "expiry_date", "freshness_label", "status"]
    writer.writerow(fields)
    for item in shown:
        # Prefix formula characters so spreadsheet apps treat them as text.
        writer.writerow([f"'{v}" if str(v).startswith(("=", "+", "-", "@")) else v for v in (item[f] for f in fields)])
    st.download_button("Export CSV", out.getvalue(), "foodfresh_history.csv", "text/csv")
    columns = st.columns(3)
    for n, item in enumerate(shown):
        with columns[n % 3], ui.card(f"hist{item['id']}"):
            score = f' · {item["freshness_score"]:.0f}%' if item["freshness_score"] is not None else ""
            ui.html(f'{ui.thumb(item, "w-full h-40 rounded-2xl")}'
                    f'<div class="flex justify-between gap-2 mt-3"><span class="text-sm font-bold text-primary">{ui.escape(item["food_name"])}</span>'
                    f'<span class="px-2 py-1 rounded-full bg-secondary-container text-[10px] font-bold">{item["status"].title()}</span></div>'
                    f'<div class="text-xs text-on-surface-variant mt-1">{item["freshness_label"] or "Not scanned"}{score} · {item["storage"]}</div>'
                    f'<div class="text-[11px] text-on-surface-variant mt-1">Added {item["purchase_date"]} · Best before {item["expiry_date"] or "not set"}</div>')
            x, y, z = st.columns(3)
            active = item["status"] == "active"
            x.button("Eaten", key=f"he{item['id']}", disabled=not active, on_click=outcome, args=(item["id"], "consumed"), width="stretch")
            y.button("Wasted", key=f"hw{item['id']}", disabled=not active, on_click=outcome, args=(item["id"], "wasted"), width="stretch")
            z.button("Delete", key=f"hd{item['id']}", on_click=delete, args=(item["id"],), width="stretch")
