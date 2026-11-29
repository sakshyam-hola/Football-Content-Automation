"""
FootyFlow AI - Analytics Page
Analytics Agent monitors audience retention graphs, CTR, watch time, and virality metrics.
"""
import streamlit as st
from dashboard.components import render_page_header, render_kpi_card, fetch_api


def render_analytics_page():
    render_page_header(
        title="Analytics Agent",
        subtitle="Post-publication retention curve evaluation, engagement KPIs, and topical performance tracking.",
        badge="Agent: Analytics (Placeholder)"
    )

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("Total Views", "148,200", subtitle="Last 30 Days", delta="↑ +24%")
    with c2:
        render_kpi_card("Avg Retention Rate", "74.2%", subtitle="Target: > 70%", delta="↑ +3.5%")
    with c3:
        render_kpi_card("3-Sec Hook Rate", "88.6%", subtitle="Curiosity Hold", delta="↑ +1.8%")
    with c4:
        render_kpi_card("Subscriber Gain", "+1,420", subtitle="Shorts Conversion", delta="↑ +18%")

    st.write("")
    col1, col2 = st.columns([3, 2])

    with col1:
        st.subheader("📈 Retention Curve Analysis")

        if st.button("📊 Refresh Analytics Telemetry (Placeholder)"):
            with st.spinner("Fetching analytics telemetry..."):
                res = fetch_api("agents/analytics/run", method="POST", payload={})
                if res.get("success"):
                    st.success("Analytics Agent telemetry synchronized.")
                    st.json(res["data"])
                else:
                    st.error(f"Error: {res.get('error')}")

        st.caption("Typical Retention Progression (Simulated Baseline):")
        # Simple simulated retention chart using Streamlit line chart
        import pandas as pd
        retention_data = pd.DataFrame({
            "Seconds": [0, 3, 10, 20, 30, 45, 55],
            "Viewer Percentage (%)": [100, 88, 82, 77, 74, 71, 68]
        }).set_index("Seconds")
        st.line_chart(retention_data)

    with col2:
        st.subheader("🏆 Top Performing Formats")
        formats = [
            ("Tactical Breakdown", "78.4% APV", "High Shares"),
            ("Controversial Referee Call", "82.1% APV", "High Comments"),
            ("Wonderkid Radar Stats", "71.0% APV", "High Saves"),
            ("Historic Match Rewind", "69.5% APV", "High Watch Time")
        ]
        for name, apv, trait in formats:
            st.markdown(
                f"""
                <div class="ff-card" style="padding:14px;">
                    <div style="display:flex; justify-content:space-between;">
                        <strong>{name}</strong>
                        <span class="badge-ready">{apv}</span>
                    </div>
                    <span class="ff-capability-pill" style="margin-top:6px;">{trait}</span>
                </div>
                """,
                unsafe_allow_html=True
            )
