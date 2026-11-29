"""
FootyFlow AI - Video Production Page
Video Production Agent & FFmpeg vertical video rendering engine.
"""
import streamlit as st
from dashboard.components import render_page_header, render_kpi_card, fetch_api


def render_video_production_page():
    render_page_header(
        title="Video Production Agent",
        subtitle="Automated 9:16 vertical video stitching, animated captions, and audio assembly via FFmpeg.",
        badge="Engine: FFmpeg Ready"
    )

    # Check FFmpeg status via API
    health_res = fetch_api("health")
    ffmpeg_info = {}
    if health_res.get("success"):
        ffmpeg_info = health_res["data"].get("services", {}).get("ffmpeg", {})

    c1, c2, c3 = st.columns(3)
    with c1:
        is_avail = ffmpeg_info.get("available", True)
        render_kpi_card("FFmpeg Binary", "Detected" if is_avail else "Missing", subtitle="System PATH", delta="● 9.0.2")
    with c2:
        render_kpi_card("Video Format", "1080 x 1920", subtitle="9:16 Aspect Ratio", delta="● Vertical")
    with c3:
        render_kpi_card("Render Engine", "libx264", subtitle="CRF 20 / 30 FPS", delta="● Standard")

    st.write("")
    col1, col2 = st.columns([3, 2])

    with col1:
        st.subheader("🎬 Render Job Queue")
        
        # Test placeholder execution
        if st.button("⚡ Test Video Agent Render (Placeholder)"):
            with st.spinner("Testing Video Production Agent placeholder..."):
                res = fetch_api("agents/video_production/run", method="POST", payload={"profile": "vertical_short"})
                if res.get("success"):
                    st.success("✅ Video Production Agent placeholder executed.")
                    st.json(res["data"])
                else:
                    st.error(f"Failed: {res.get('error')}")

        st.caption("Active & queued video renders:")
        sample_jobs = [
            {
                "id": "JOB-101",
                "title": "Why Real Madrid's Diamond Midfield Dismantled the Press",
                "status": "Ready to Render",
                "format": "9:16 (Shorts / Reels)",
                "est_duration": "48s"
            },
            {
                "id": "JOB-102",
                "title": "The $100M Wonderkid Dominating Bundesliga Duels",
                "status": "Queued",
                "format": "9:16 (TikTok)",
                "est_duration": "42s"
            }
        ]

        for job in sample_jobs:
            st.markdown(
                f"""
                <div class="ff-card">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        <strong>{job['id']} — {job['title']}</strong>
                        <span class="badge-ready">{job['status']}</span>
                    </div>
                    <div style="margin-top:8px;">
                        <span class="badge-platform">{job['format']}</span>
                        <span class="ff-capability-pill">Est. Duration: {job['est_duration']}</span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

    with col2:
        st.subheader("📱 Vertical Canvas Preview")
        st.markdown(
            """
            <div style="
                width: 200px;
                height: 355px;
                margin: 0 auto;
                background: #0B111A;
                border: 2px dashed #00FF87;
                border-radius: 16px;
                display: flex;
                flex-direction: column;
                justify-content: center;
                align-items: center;
                padding: 16px;
                text-align: center;
            ">
                <span style="font-size: 2rem;">⚽</span>
                <p style="color: #00FF87; font-weight: 700; margin-top: 10px; font-size: 0.9rem;">9:16 CANVAS</p>
                <p style="color: #64748B; font-size: 0.75rem;">1080 x 1920<br>YouTube Shorts<br>Instagram Reels<br>TikTok</p>
            </div>
            """,
            unsafe_allow_html=True
        )
