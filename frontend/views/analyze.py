from datetime import date

import streamlit as st

import api
import ui


def run(image, storage, days, override=None):
    name, data = image
    form = {"storage": storage, "days_since_purchase": str(days)}
    if override:
        form["food_override"] = override
    with st.spinner("Running PyTorch recognition and TensorFlow freshness models…"):
        result = api.post("/api/analyze", files={"file": (name, data)}, data=form)
    st.session_state.analysis = {**result, "storage": storage, "days": days}


def render():
    ui.heading("Analyze Food", "Inspect produce photos, evaluate visible quality, and estimate shelf life with deep learning.")
    left, right = st.columns([5, 7], gap="large")
    foods = api.get("/api/models")["foods"]
    with left:
        with ui.card("source"):
            ui.html('<div class="flex justify-between"><h3 class="text-sm font-bold text-primary">Produce Photo Source</h3>'
                    '<span class="text-[11px] font-semibold">Camera or File</span></div>')
            upload_tab, camera_tab = st.tabs(["📄 Upload Image", "📷 Take Photo"])
            with upload_tab:
                upload = st.file_uploader("Upload or take a food photo", type=["jpg", "jpeg", "png", "webp"])
            with camera_tab:
                use_camera = st.toggle("Turn on camera")
                shot = st.camera_input("Take a photo") if use_camera else None
        with ui.card("context"):
            ui.html('<h3 class="text-sm font-bold text-primary">🗄️ Pantry Context (Storage Signal)</h3>')
            storage = st.radio("Storage Environment", ["countertop", "refrigerated"], horizontal=True,
                               format_func={"countertop": "☀️ Countertop ~21°C", "refrigerated": "❄️ Crisper Chill ~4°C"}.get)
            days = st.slider("Days on Counter / In Pantry", 0, 14, 2)
            source = shot or upload
            if st.button("Analyze Food", type="primary", width="stretch", disabled=source is None,
                         icon=":material/search_insights:"):
                run((source.name, source.getvalue()), storage, days)
                st.session_state.analysis_image = (source.name, source.getvalue())
        if source is None:
            st.session_state.pop("analysis", None)

    with right:
        result = st.session_state.get("analysis")
        if source is None:
            ui.empty("🌿", "Produce Analysis Workbench Ready", "Upload or capture a food photo to begin. Then click “Analyze Food”.")
        elif not result or st.session_state.get("analysis_image", ("", b""))[1] != source.getvalue():
            st.image(source, width=360)
            ui.empty("📷", "Photo Ready for Analysis", "Adjust storage settings if needed, then click “Analyze Food”.")
        else:
            show(result, foods)


def show(r, foods):
    fresh, rank, top = r["freshness"], r["priority"], r["predictions"][0]
    with ui.card("result"):
        a, b = st.columns(2)
        a.image(r["thumbnail"], caption="Your photo", width="stretch")
        b.image(r["heatmap"], caption="Class activation map: what drove the freshness score", width="stretch")
        title = ui.escape(r["food"] or "Low Confidence Recognition")
        note = f'{top["confidence"]:.1%} top-1 confidence' if r["food"] else \
            "The model is below the 50% threshold. Choose the food yourself below."
        ui.html(f'<div class="text-3xl font-extrabold text-primary">{title}</div><div class="text-xs text-secondary font-bold">{note}</div>')
        default = foods.index(r["food"]) if r["food"] in foods else None
        choice = st.selectbox("Wrong or unsure? Correct the food", foods, index=default, key=f"fix{r['prediction_id']}")
        if choice and choice != r["food"]:
            run(st.session_state.analysis_image, r["storage"], r["days"], choice)
            st.rerun()
        rows = "".join(f'<div class="flex justify-between text-xs font-bold p-2 rounded-xl bg-white border border-surface-container-high">'
                       f'<span class="text-primary">{i}. {p["food"]}</span><span class="text-secondary">{p["confidence"]:.1%}</span></div>'
                       for i, p in enumerate(r["predictions"], 1))
        ui.html(f'<div class="p-4 rounded-2xl bg-surface-container-low space-y-2"><h3 class="text-xs font-bold uppercase text-secondary">Top Predictions</h3>{rows}</div>')

        box = lambda head, body, foot: (f'<div class="p-4 rounded-2xl bg-surface-container-low border border-surface-container-high">'
                                        f'<div class="text-[11px] font-bold uppercase text-on-surface-variant">{head}</div>{body}'
                                        f'<div class="text-[10px] text-on-surface-variant mt-2">{foot}</div></div>')
        big = 'class="text-base font-extrabold text-primary mt-1"'
        if rank:
            days_left = max(0, (date.fromisoformat(r["expiry_date"]) - date.today()).days)
            shelf = f'<div {big}>{days_left} day(s)</div>'
            eat = f'<div class="mt-1"><span class="px-2 py-1 rounded-lg text-xs font-extrabold {ui.TIER_STYLE[rank["tier"]]}">{rank["badge"]}</span></div><p class="text-[11px] mt-1">{rank["reason"]}</p>'
        else:
            shelf = eat = f'<div {big}>Select the food</div>'
        ui.html('<div class="grid grid-cols-1 sm:grid-cols-3 gap-3">'
                + box("Estimated Visible Freshness", f'<div {big}>{fresh["label"]} ({fresh["score"]:.1f}%)</div>', "TensorFlow MobileNetV2")
                + box("Shelf-Life", shelf, "Reference-days rule") + box("Eat First Priority", eat, "Deterministic decision rule") + "</div>")
        if r["food"] and not fresh["validated"]:
            st.warning(f"The freshness model was trained and tested only on apples, bananas and oranges. "
                       f"Treat the score for {r['food']} as experimental.")
        st.caption(f"Models ran in {r['latency_ms']} ms. A photo cannot show whether food is safe to eat.")
        x, y = st.columns(2)
        if x.button("Save to Pantry History", type="primary", disabled=not r["food"], width="stretch", icon=":material/bookmark_add:"):
            api.post("/api/pantry", json={
                "food_name": r["food"], "source": "scan", "storage": r["storage"], "days_since_purchase": r["days"],
                "freshness_label": fresh["label"], "freshness_score": fresh["score"], "confidence": top["confidence"],
                "thumbnail": r["thumbnail"], "prediction_id": r["prediction_id"]})
            st.toast(f"{r['food']} saved to your pantry.")
        y.button("Ask FreshoBuddy", key="ask_after", on_click=ui.go, args=("buddy",), width="stretch",
                 kwargs={"draft": f"How should I store {r['food'] or 'this produce'}?"})
