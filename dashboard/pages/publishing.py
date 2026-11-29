"""
FootyFlow AI - Publishing Page
Publishing Agent coordinates posting schedules, metadata, and n8n webhooks.
"""
import streamlit as st
from dashboard.components import render_page_header, render_kpi_card, fetch_api


def render_publishing_page():
    render_page_header(
        title="Publishing Agent",
        subtitle="Schedules vertical content distribution, formats metadata, and triggers automated workflows.",
        badge="Agent: Publishing (Placeholder)"
    )

    c1, c2, c3 = st.columns(3)
    with c1:
        render_kpi_card("Scheduled Posts", "0", subtitle="Queue Pending", delta="○ Idle")
    with c2:
        render_kpi_card("Connected Channels", "3", subtitle="Shorts, Reels, TikTok", delta="● Ready")
    with c3:
        render_kpi_card("Automation Link", "Python / n8n", subtitle="Workflow Engine", delta="● Configured")

    st.write("")
    col1, col2 = st.columns([3, 2])

    with col1:
        st.subheader("🚀 Distribution Schedule Queue")

        if st.button("⚡ Test Publishing Agent (Placeholder)"):
            with st.spinner("Invoking Publishing Agent..."):
                res = fetch_api("agents/publishing/run", method="POST", payload={"simulate": True})
                if res.get("success"):
                    st.success("Publishing Agent placeholder ran successfully.")
                    st.json(res["data"])
                else:
                    st.error(f"Error: {res.get('error')}")

        st.caption("Distribution Queue:")
        st.markdown(
            """
            <div class="ff-card">
                <div style="display:flex; justify-content:space-between; align-items:center;">
                    <strong style="color:#F8FAFC;">Real Madrid Diamond Midfield Breakdown</strong>
                    <span class="badge-placeholder">Awaiting Render</span>
                </div>
                <p style="color:#94A3B8; font-size:0.85rem; margin-top:6px;">
                    Target: YouTube Shorts & Instagram Reels | Scheduled: 17:30 UTC (Pre-Match Window)
                </p>
                <div>
                    <span class="badge-platform">#ChampionsLeague</span>
                    <span class="badge-platform">#FootballTactics</span>
                    <span class="badge-platform">#RealMadrid</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    with col2:
        st.subheader("🔌 Connected Accounts & Webhooks")
        platforms = [
            ("YouTube Shorts", "Channel: @FootyFlowTactics", "Connected (OAuth)"),
            ("Instagram Reels", "Handle: @footyflow.ai", "Connected (Graph API)"),
            ("TikTok", "Handle: @footyflow_official", "Connected (Creator API)"),
            ("n8n Workflow Hub", "Local Automation Server", "Ready (Webhook)")
        ]
        for name, handle, status in platforms:
            st.markdown(
                f"""
                <div class="ff-card" style="padding:14px;">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        <strong>{name}</strong>
                        <span class="badge-ready">{status}</span>
                    </div>
                    <p style="color:#94A3B8; font-size:0.8rem; margin:4px 0 0 0;">{handle}</p>
                </div>
                """,
                unsafe_allow_html=True
            )
