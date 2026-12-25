"""Small client for the FastAPI backend. The frontend never touches the database or models directly."""
import os

import httpx
import streamlit as st

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")


class ApiError(Exception):
    pass


def call(method: str, path: str, **kwargs):
    headers = {}
    if st.session_state.get("token"):
        headers["Authorization"] = f"Bearer {st.session_state.token}"
    try:
        r = httpx.request(method, API_URL + path, headers=headers, timeout=120, **kwargs)
    except httpx.HTTPError:
        raise ApiError(f"Cannot reach the API at {API_URL}. Is the backend running?")
    if r.status_code == 401 and st.session_state.get("token"):
        st.session_state.clear()
        st.session_state.page = "login"
        st.rerun()
    if r.is_error:
        try:
            detail = r.json()["detail"]
        except Exception:
            detail = r.text[:200]
        if isinstance(detail, list):
            detail = "; ".join(f"{d['loc'][-1]}: {d['msg']}" for d in detail)
        raise ApiError(str(detail))
    return r.json() if r.content else None


def get(path, **kw):
    return call("GET", path, **kw)


def post(path, **kw):
    return call("POST", path, **kw)
