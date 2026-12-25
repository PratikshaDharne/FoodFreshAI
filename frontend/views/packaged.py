import streamlit as st

import api
import ui


def fill(product: dict):
    n = product.get("nutrition") or {}
    st.session_state.update(
        p_name=product.get("product_name", ""), p_brand=product.get("brand", ""), p_code=product.get("barcode", ""),
        p_ing=product.get("ingredients", ""),
        **{f"p_{k}": "" if n.get(k) is None else str(n[k]) for k in ("calories", "protein", "carbs", "fat")})


def lookup(code: str):
    try:
        fill(api.get(f"/api/barcode/{code.strip()}"))
        st.success("Product found. Review the details below.")
    except api.ApiError as exc:
        st.session_state.p_code = code.strip()
        st.warning(str(exc))


def render():
    ui.heading("📦 Packaged Food Scanner", "Scan product barcodes or label photos to capture expiry dates and nutrition into your pantry.")
    bar, label, manual = st.tabs(["▥ Barcode Scan", "🔤 Label OCR", "📝 Manual Entry"])
    with bar:
        a, b = st.columns(2)
        with a, ui.card("barcode_image"):
            ui.html('<h3 class="text-sm font-bold text-primary">📷 Barcode Scanner</h3>')
            photo = st.file_uploader("Upload a barcode image", type=["jpg", "jpeg", "png"], key="bar_file")
            if st.button("Scan Barcode", disabled=photo is None, width="stretch"):
                try:
                    lookup(api.post("/api/barcode/scan", files={"file": (photo.name, photo.getvalue())})["barcode"])
                except api.ApiError as exc:
                    st.warning(str(exc))
        with b, ui.card("barcode_direct"):
            ui.html('<h3 class="text-sm font-bold text-primary">🔎 Direct Barcode Lookup</h3>')
            code = st.text_input("8 to 14 digit barcode", placeholder="e.g. 3017620422003")
            if st.button("Look Up", type="primary", disabled=not code, width="stretch"):
                lookup(code)
    with label, ui.card("ocr"):
        photo = st.file_uploader("Upload a photo of the label", type=["jpg", "jpeg", "png"], key="ocr_file")
        if st.button("Read Label", disabled=photo is None):
            out = api.post("/api/ocr", files={"file": (photo.name, photo.getvalue())})
            st.code(out["text"] or "No text recognised.")
            st.info("Dates found (check which is the expiry): " + (", ".join(out["dates"]) or "none"))
    with manual:
        ui.empty("📝", "Manual Entry", "Fill in the form below with the details from your package.")

    with st.form("product"):
        ui.html('<h3 class="text-base font-bold text-primary">📋 Review & Verify Product Details</h3>')
        a, b = st.columns([3, 2])
        name = a.text_input("Product Name *", key="p_name", placeholder="e.g. Organic Rolled Oats")
        brand = b.text_input("Brand / Producer", key="p_brand")
        a, b, c = st.columns(3)
        code = a.text_input("Barcode (EAN/UPC)", key="p_code")
        expiry = b.date_input("Expiry Date / Best Before", value=None, format="DD/MM/YYYY")
        storage = c.selectbox("Storage Environment", ["pantry", "refrigerated", "freezer", "countertop"])
        ingredients = st.text_area("Ingredients", key="p_ing")
        nutrition = {k: col.text_input(k.title(), key=f"p_{k}")
                     for k, col in zip(("calories", "protein", "carbs", "fat"), st.columns(4))}
        if st.form_submit_button("Save to Pantry", type="primary"):
            if not name.strip():
                st.error("Enter a product name.")
            else:
                api.post("/api/pantry", json={
                    "food_name": name.strip(), "source": "packaged", "storage": storage,
                    "expiry_date": expiry.isoformat() if expiry else None,
                    "details": {"brand": brand, "barcode": code, "ingredients": ingredients, "nutrition": nutrition}})
                st.success(f"{name} saved to your pantry.")
