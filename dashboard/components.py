"""
FootyFlow AI - UI Components & API Connector
"""
import requests
import streamlit as st
from typing import Dict, Any, Optional
from backend.config import settings

BACKEND_API_BASE = f"http://{settings.API_HOST}:{settings.API_PORT}/api/v1"


def fetch_api(
    endpoint: str,
    method: str = "GET",
    payload: Optional[Dict[str, Any]] = None,
    params: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Safely executes an HTTP request to the FastAPI backend.
    Returns error metadata if the backend is not yet started.
    """
    url = f"{BACKEND_API_BASE}/{endpoint.lstrip('/')}"
    try:
        m = method.upper()
        if m in ["POST", "PATCH", "PUT"]:
            response = requests.request(m, url, json=payload or {}, params=params, timeout=6.0)
        elif m == "DELETE":
            response = requests.delete(url, params=params, timeout=6.0)
        else:
            response = requests.get(url, params=params, timeout=6.0)
        
        if response.status_code in [200, 201]:
            return {"success": True, "data": response.json(), "status_code": response.status_code}

        # Try to parse clean detail message from JSON error response
        error_msg = f"API returned HTTP {response.status_code}: {response.text}"
        try:
            err_json = response.json()
            if isinstance(err_json, dict) and "detail" in err_json:
                error_msg = err_json["detail"]
        except Exception:
            pass

        return {
            "success": False,
            "status_code": response.status_code,
            "error": error_msg,
        }
    except requests.exceptions.ConnectionError:
        return {
            "success": False,
            "status_code": 503,
            "error": f"Backend API is offline. Ensure FastAPI is running on port {settings.API_PORT}.",
            "is_offline": True,
        }
    except Exception as exc:
        return {"success": False, "status_code": 500, "error": str(exc)}


def upload_file_api(endpoint: str, file_bytes: bytes, filename: str, form_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Uploads a binary file with form fields to the FastAPI backend.
    """
    url = f"{BACKEND_API_BASE}/{endpoint.lstrip('/')}"
    try:
        files = {"file": (filename, file_bytes, "application/octet-stream")}
        response = requests.post(url, data=form_data or {}, files=files, timeout=25.0)
        if response.status_code in [200, 201]:
            return {"success": True, "data": response.json()}
        return {
            "success": False,
            "error": f"API returned HTTP {response.status_code}: {response.text}"
        }
    except requests.exceptions.ConnectionError:
        return {
            "success": False,
            "error": f"Backend API is offline. Ensure FastAPI is running on port {settings.API_PORT}.",
            "is_offline": True
        }
    except Exception as exc:
        return {"success": False, "error": str(exc)}


def render_page_header(title: str, subtitle: str, badge: str = "Active Phase: Foundation"):
    """Renders consistent top banner on all dashboard pages."""
    col1, col2 = st.columns([4, 1])
    with col1:
        st.markdown(f"## {title}")
        st.markdown(f"<p style='color: #94A3B8; margin-top: -10px;'>{subtitle}</p>", unsafe_allow_html=True)
    with col2:
        st.markdown(
            f"<div style='text-align: right; padding-top: 10px;'>"
            f"<span class='badge-ready'>{badge}</span>"
            f"</div>",
            unsafe_allow_html=True
        )
    st.divider()


def render_kpi_card(title: str, value: str, subtitle: str = "", delta: str = ""):
    """Renders high-contrast KPI metric tile."""
    st.markdown(
        f"""
        <div class="ff-kpi-card">
            <div class="ff-kpi-title">{title}</div>
            <div class="ff-kpi-value">{value}</div>
            <div class="ff-kpi-delta">{delta} <span style="color:#64748B;">{subtitle}</span></div>
        </div>
        """,
        unsafe_allow_html=True
    )


def render_agent_card(agent: Dict[str, Any]):
    """Renders a card representing an agent's status, purpose, and capabilities."""
    badge_class = "badge-placeholder" if agent.get("is_placeholder", True) else "badge-ready"
    badge_label = "Placeholder (Phase 2+)" if agent.get("is_placeholder", True) else "Ready"

    caps = agent.get("capabilities", [])
    pills_html = "".join([f"<span class='ff-capability-pill'>{c}</span>" for c in caps])

    st.markdown(
        f"""
        <div class="ff-card">
            <div class="ff-agent-header">
                <span class="ff-agent-title">⚽ {agent.get('display_name', 'Agent')}</span>
                <span class="{badge_class}">{badge_label}</span>
            </div>
            <p style="color: #94A3B8; font-size: 0.9rem; margin-bottom: 12px;">
                {agent.get('description', '')}
            </p>
            <div>
                {pills_html}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )
