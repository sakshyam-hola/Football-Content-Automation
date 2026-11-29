"""
FootyFlow AI - Settings Page
System diagnostics, database inspection, Ollama configuration, and environment verification.
"""
import streamlit as st
from backend.config import settings
from backend.database import check_db_connection
from backend.services.ffmpeg_service import ffmpeg_service
from dashboard.components import render_page_header, fetch_api


def render_settings_page():
    render_page_header(
        title="Settings & System Diagnostics",
        subtitle="Configure backend endpoints, local AI connection, and inspect local database integrity.",
        badge="Config: Development"
    )

    tab1, tab2, tab3 = st.tabs(["⚙️ Environment Settings", "🩺 Diagnostic Health", "🗄️ Database Inspector"])

    with tab1:
        st.subheader("Application Environment")
        st.caption("Settings loaded securely from `.env` file via `python-dotenv` & Pydantic.")

        c1, c2 = st.columns(2)
        with c1:
            st.text_input("Application Name", value=settings.APP_NAME, disabled=True)
            st.text_input("API Host & Port", value=f"{settings.API_HOST}:{settings.API_PORT}", disabled=True)
            st.text_input("SQLite Database URL", value=settings.DATABASE_URL, disabled=True)
        with c2:
            st.text_input("Local AI (Ollama Base URL)", value=settings.OLLAMA_BASE_URL, disabled=True)
            st.text_input("Configured Ollama Model", value=settings.OLLAMA_MODEL, disabled=True)
            st.text_input("FFmpeg Binary Path", value=settings.FFMPEG_BINARY_PATH, disabled=True)

        st.info("💡 To modify settings, edit the `.env` file in the project root directory and restart the application.")

    with tab2:
        st.subheader("Subsystem Diagnostic Checks")
        
        # Test SQLite Connection
        db_check = check_db_connection()
        col_db, col_ffmpeg, col_ollama = st.columns(3)
        
        with col_db:
            st.markdown(
                f"""
                <div class="ff-card">
                    <h4>SQLite Database</h4>
                    <p>Status: <span class="badge-ready">{db_check.get('status', 'unknown').upper()}</span></p>
                    <p style="color:#94A3B8; font-size:0.8rem;">File: <code>data/footyflow.db</code></p>
                </div>
                """,
                unsafe_allow_html=True
            )

        # Test FFmpeg
        ff_check = ffmpeg_service.check_status()
        with col_ffmpeg:
            badge = "badge-ready" if ff_check.get("available") else "badge-placeholder"
            st.markdown(
                f"""
                <div class="ff-card">
                    <h4>FFmpeg Binary</h4>
                    <p>Status: <span class="{badge}">{'AVAILABLE' if ff_check.get('available') else 'MISSING'}</span></p>
                    <p style="color:#94A3B8; font-size:0.8rem;">Path: <code>{ff_check.get('binary_path', 'Not found')}</code></p>
                </div>
                """,
                unsafe_allow_html=True
            )

        # Test Ollama API
        with col_ollama:
            st.markdown(
                f"""
                <div class="ff-card">
                    <h4>Ollama Local AI</h4>
                    <p>Endpoint: <code>{settings.OLLAMA_BASE_URL}</code></p>
                    <p style="color:#94A3B8; font-size:0.8rem;">Local model execution provider.</p>
                </div>
                """,
                unsafe_allow_html=True
            )

    with tab3:
        st.subheader("Database Tables")
        st.caption("Inspecting SQLite schema tables initialized by SQLAlchemy.")
        
        tables = [
            ("research_topics", "Stores discovered football trends, matchday statistics, and story seeds."),
            ("content_items", "Drafts, scripts, voiceover paths, and platform metadata."),
            ("video_jobs", "Queue for FFmpeg vertical 9:16 rendering jobs and status."),
            ("agent_executions", "Execution log tracking agent runs and placeholder outputs."),
            ("system_logs", "Structured system logs and error details.")
        ]

        for tname, tdesc in tables:
            st.markdown(
                f"""
                <div class="ff-card" style="padding: 12px 16px;">
                    <strong><code>{tname}</code></strong> — <span style="color:#94A3B8; font-size:0.85rem;">{tdesc}</span>
                </div>
                """,
                unsafe_allow_html=True
            )
