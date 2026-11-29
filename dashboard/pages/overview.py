"""
FootyFlow AI - Overview Page
High-level control room showing system health, active agents, and pipeline status.
"""
import streamlit as st
from dashboard.components import render_page_header, render_kpi_card, render_agent_card, fetch_api


def render_overview_page():
    render_page_header(
        title="Command Center",
        subtitle="End-to-end automated short-form football media production pipeline.",
        badge="Engine: Healthy"
    )

    # Subsystem Health Bar
    health_res = fetch_api("health")
    if health_res.get("success"):
        data = health_res["data"]
        db_stat = data.get("database", {}).get("status", "unknown")
        ollama_stat = data.get("services", {}).get("ollama", {}).get("status", "unknown")
        ffmpeg_stat = "available" if data.get("services", {}).get("ffmpeg", {}).get("available") else "missing"

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            render_kpi_card("API Backend", "Online", subtitle="FastAPI v0.1.0", delta="● Live")
        with c2:
            render_kpi_card("Database", db_stat.capitalize(), subtitle="SQLite Engine", delta="● Connected")
        with c3:
            render_kpi_card("Local AI (Ollama)", ollama_stat.capitalize(), subtitle="Llama 3.2", delta="● Configured")
        with c4:
            render_kpi_card("Video Renderer", ffmpeg_stat.capitalize(), subtitle="FFmpeg 9.0", delta="● Ready")
    else:
        st.warning("⚠️ Backend API is currently disconnected. Run `uvicorn backend.main:app` to start the service.")
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            render_kpi_card("API Backend", "Offline", subtitle="Port 8000", delta="○ Waiting")
        with c2:
            render_kpi_card("Database", "Ready", subtitle="SQLite Local", delta="● Available")
        with c3:
            render_kpi_card("Local AI", "Ollama", subtitle="Local port 11434", delta="● Standby")
        with c4:
            render_kpi_card("Video Renderer", "FFmpeg", subtitle="System PATH", delta="● Standby")

    st.write("")
    st.subheader("⚽ Production Pipeline Architecture")
    st.caption("Visualizing the modular multi-agent pipeline designed for YouTube Shorts, Reels, and TikTok.")

    # High-level pipeline stage pills
    st.markdown(
        """
        <div style="background: #111827; border: 1px solid #1F2937; border-radius: 8px; padding: 16px; margin-bottom: 24px;">
            <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; font-size: 0.85rem; font-weight: 600;">
                <span class="badge-platform">1. Research</span> ➔
                <span class="badge-platform">2. Scripting</span> ➔
                <span class="badge-platform">3. Voice (TTS)</span> ➔
                <span class="badge-platform">4. Visuals</span> ➔
                <span class="badge-platform">5. Video Assembly</span> ➔
                <span class="badge-platform">6. Monetization Check</span> ➔
                <span class="badge-platform">7. Policy Audit</span> ➔
                <span class="badge-platform">8. Publishing</span> ➔
                <span class="badge-platform">9. Analytics</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # Agents List
    st.subheader("🤖 Modular Agent Roster")
    st.caption("All 9 specialized agents are scaffolded with clean interfaces and placeholder safety handlers.")

    agents_res = fetch_api("agents")
    if agents_res.get("success"):
        agent_list = agents_res["data"].get("agents", [])
        
        # Display in 2 columns
        col_left, col_right = st.columns(2)
        for idx, agent in enumerate(agent_list):
            target_col = col_left if idx % 2 == 0 else col_right
            with target_col:
                render_agent_card(agent)
    else:
        st.info("Agent roster will be dynamically fetched once backend API is running.")
