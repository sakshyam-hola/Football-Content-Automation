"""
FootyFlow AI - Policy Intelligence Page
Monitors platform algorithms, community standards, and terms of service.
"""
import streamlit as st
from dashboard.components import render_page_header, fetch_api


def render_policy_page():
    render_page_header(
        title="Policy Intelligence Agent",
        subtitle="Tracks platform terms, community guidelines, and monetization policies for Shorts, Reels, and TikTok.",
        badge="Agent: Policy (Placeholder)"
    )

    # Trigger agent
    if st.button("📡 Scan Platform Policy Updates (Placeholder)"):
        with st.spinner("Checking policy intelligence updates..."):
            res = fetch_api("agents/policy_intelligence/run", method="POST", payload={})
            if res.get("success"):
                st.success("Policy Intelligence check completed.")
                st.json(res["data"])
            else:
                st.error(f"Error: {res.get('error')}")

    st.write("")
    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown(
            """
            <div class="ff-card">
                <span class="badge-platform">YouTube Shorts</span>
                <h4 style="color:#F8FAFC; margin-top:10px;">YPP Guidelines</h4>
                <ul style="color:#94A3B8; font-size:0.85rem; padding-left:18px;">
                    <li>Max duration: 60 seconds.</li>
                    <li>Reused content policy requires significant commentary.</li>
                    <li>Thumbnails auto-selected on mobile or uploaded via studio.</li>
                    <li>Hashtag limit: 3-5 high-relevance tags.</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True
        )

    with col2:
        st.markdown(
            """
            <div class="ff-card">
                <span class="badge-platform">Instagram Reels</span>
                <h4 style="color:#F8FAFC; margin-top:10px;">Recommendation Rules</h4>
                <ul style="color:#94A3B8; font-size:0.85rem; padding-left:18px;">
                    <li>No visible third-party watermarks (e.g. TikTok logo).</li>
                    <li>Border bars or low resolution are deprioritized by algorithm.</li>
                    <li>Caption character limit: 2,200 chars.</li>
                    <li>Optimal aspect ratio: Strict 9:16 vertical.</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True
        )

    with col3:
        st.markdown(
            """
            <div class="ff-card">
                <span class="badge-platform">TikTok</span>
                <h4 style="color:#F8FAFC; margin-top:10px;">Creator Rewards Program</h4>
                <ul style="color:#94A3B8; font-size:0.85rem; padding-left:18px;">
                    <li>Rewards require original videos longer than 1 minute.</li>
                    <li>Short viral clips (<60s) build follower base and reach.</li>
                    <li>Zero tolerance for misleading clickbait titles.</li>
                    <li>Trending sound attachment increases discoverability.</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True
        )
