"""Shows the real training and test metrics of the two deep-learning models."""
import plotly.graph_objects as go
import streamlit as st

import api
import ui
from views.analytics import style


def render():
    ui.heading("🧠 Model Lab", "Architecture, training curves and held-out results of the deep-learning models.")
    report = api.get("/api/models")
    food, fresh = report["food"], report["freshness"]
    if food:
        v = food["validation"]
        with ui.card("m_food"):
            st.markdown(f"#### Food recognition · {food['framework']} · {food['architecture']}")
            ui.stats([ui.stat("Classes", len(food["classes"])), ui.stat("Training images", food["split"]["train"]),
                      ui.stat("Validation accuracy", f'{v["accuracy"]:.1%}', "mostly studio images"),
                      ui.stat("Validation macro-F1", f'{v["macro_f1"]:.3f}')])
            h = food["history"]
            style(go.Figure(go.Scatter(x=[r["epoch"] for r in h], y=[r["accuracy"] for r in h], name="val accuracy")))
            st.caption("Accuracy on phone photos is lower than this: most training images are studio shots.")
    if fresh:
        t = fresh["test"]
        with ui.card("m_fresh"):
            st.markdown(f"#### Freshness · {fresh['framework']} · {fresh['architecture']}")
            ui.stats([ui.stat("Test accuracy", f'{t["accuracy"]:.1%}', f'{t["samples"]} held-out images'),
                      ui.stat("F1 (rotten)", f'{t["f1"]:.3f}'), ui.stat("ROC-AUC", f'{t["roc_auc"]:.3f}'),
                      ui.stat("Other-source accuracy", f'{fresh["external_test"]["accuracy"]:.1%}' if "external_test" in fresh else "n/a",
                              "photos from a different dataset")])
            a, b = st.columns(2)
            with a:
                st.markdown("**Confusion matrix (test)**")
                style(go.Figure(go.Heatmap(z=t["confusion_matrix"], x=["Fresh", "Rotten"], y=["Fresh", "Rotten"],
                                           texttemplate="%{z}", colorscale="Greens", yaxis="y")).update_yaxes(autorange="reversed", title="actual"))
            with b:
                st.markdown("**Training history**")
                style(go.Figure([go.Scatter(y=fresh["history"][k], name=k) for k in ("accuracy", "val_accuracy")]))
    if not (food or fresh):
        ui.empty("🧠", "No metrics found", "Train the models first (see README).")
