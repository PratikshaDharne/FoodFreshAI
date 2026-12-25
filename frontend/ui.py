"""Shared look and feel. HTML helpers use the same Tailwind classes as the original React app."""
import base64
import json
import re
from functools import lru_cache
from html import escape
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).parent
STATIC = ROOT / "static"


def html(markup: str):
    st.html(f'<div class="ff">{markup}</div>')


def inject_css():
    css = (ROOT / "styles" / "tailwind.css").read_text(encoding="utf-8")
    css += (ROOT / "styles" / "streamlit.css").read_text(encoding="utf-8")
    # st.html drops a <style> whose text looks like markup, e.g. Tailwind's syntax:"<length>".
    css = re.sub(r'syntax:"[^"]*"', 'syntax:"*"', css)
    st.html(f"<style>{css}</style>")


def go(page: str, **extra):
    st.session_state.page = page
    st.session_state.update(extra)


def nav_button(label, page, key, **kw):
    st.button(label, key=key, on_click=go, args=(page,), **kw)


def card(key: str):
    """A white rounded card that can contain Streamlit widgets."""
    return st.container(key=f"card_{key}")


def icon(name: str, cls: str = "") -> str:
    return f'<span class="material-symbols-outlined {cls}">{name}</span>'


@st.cache_data
def avatar_catalog() -> dict:
    return json.loads((STATIC / "avatars" / "catalog.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=64)
def data_uri(relative: str) -> str:
    path = STATIC / relative
    mime = {"svg": "image/svg+xml", "png": "image/png", "jpg": "image/jpeg"}[path.suffix[1:]]
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode()}"


def avatar(user: dict, size: int = 36) -> str:
    style = f"width:{size}px;height:{size}px"
    aid = user.get("avatar_id")
    if aid and (STATIC / "avatars" / f"{Path(aid).name}.svg").exists():
        return (f'<img src="app/static/avatars/{escape(Path(aid).name)}.svg" style="{style}" '
                'class="rounded-full object-cover shrink-0">')
    initials = "".join(w[0] for w in user["full_name"].split()[:2]).upper()
    return (f'<span style="{style}" class="rounded-full bg-secondary-container text-primary font-extrabold '
            f'text-xs flex items-center justify-center shrink-0">{escape(initials)}</span>')


def heading(title: str, subtitle: str):
    html(f'<h1 class="text-2xl sm:text-3xl font-extrabold text-primary">{title}</h1>'
         f'<p class="text-sm text-on-surface-variant mt-1">{subtitle}</p>')


def empty(emoji: str, title: str, body: str):
    html(f'<div class="p-10 rounded-3xl bg-surface-container-low/60 border border-dashed '
         f'border-surface-container-high text-center space-y-3">'
         f'<div class="w-16 h-16 rounded-full bg-white mx-auto flex items-center justify-center text-3xl">{emoji}</div>'
         f'<h3 class="text-base font-bold text-primary">{title}</h3>'
         f'<p class="text-xs text-on-surface-variant max-w-sm mx-auto leading-relaxed">{body}</p></div>')


def stat(label: str, value, note: str = "", colour: str = "text-primary") -> str:
    return (f'<div class="p-4 rounded-2xl bg-white border border-surface-container-high/60">'
            f'<div class="text-xs font-bold text-on-surface-variant">{label}</div>'
            f'<div class="text-xl font-extrabold {colour} mt-1">{value}</div>'
            f'<div class="text-[11px] text-on-surface-variant mt-1">{note}</div></div>')


def stats(cells: list[str]):
    html(f'<div class="grid grid-cols-2 lg:grid-cols-4 gap-4">{"".join(cells)}</div>')


TIER_STYLE = {
    "DISCARD": "bg-rose-100 text-rose-800", "EXPIRED": "bg-rose-100 text-rose-800",
    "VERY_HIGH": "bg-rose-100 text-rose-800", "HIGH": "bg-amber-100 text-amber-800",
    "MEDIUM": "bg-yellow-100 text-yellow-800", "LOW": "bg-tertiary-fixed text-on-surface",
    "UNKNOWN": "bg-surface-container text-on-surface",
}


def thumb(item: dict, cls: str) -> str:
    if item.get("thumbnail", "") and item["thumbnail"].startswith("data:image/"):
        return f'<img src="{escape(item["thumbnail"])}" class="{cls} object-cover">'
    emoji = "📦" if item.get("source") == "packaged" else "🥬"
    return f'<div class="{cls} bg-surface-container-low flex items-center justify-center text-2xl">{emoji}</div>'
