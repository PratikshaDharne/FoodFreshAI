import api
import ui
from views.common import roadmap_cards


def render():
    ui.heading("🔔 Expiry Alerts & Smart Notifications", "Proactive food-waste alerts and shelf-life countdowns from your kitchen inventory.")
    alerts = api.get("/api/notifications")
    items = api.get("/api/eat-first")
    critical = sum(a["level"] == "critical" for a in alerts)
    ui.stats([ui.stat("TOTAL ALERTS", len(alerts), "Items needing attention"),
              ui.stat("CRITICAL / EXPIRED", critical, "Requires prompt action", "text-rose-800"),
              ui.stat("EXPIRING SOON", len(alerts) - critical, "Next 48–72 hours", "text-amber-800"),
              ui.stat("MONITORED", len(items), "Active kitchen items")])
    ids = {a["item_id"] for a in alerts}
    if ids:
        roadmap_cards([i for i in items if i["id"] in ids], "alert")
    else:
        ui.empty("🍃", "All Pantry Items Are Fresh!", "Your tracked items are within their estimated freshness windows.")
