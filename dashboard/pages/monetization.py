"""
FootyFlow AI - Monetization Guardian Page
Monetization Guardian ensures copyright compliance, fair use protection, and channel monetization safety.
"""
import streamlit as st
from dashboard.components import render_page_header, render_kpi_card, fetch_api


def render_monetization_page():
    render_page_header(
        title="Monetization Guardian",
        subtitle="Protects channel monetization eligibility, checks fair use standards, and prevents copyright strikes.",
        badge="Agent: Monetization (Placeholder)"
    )

    c1, c2, c3 = st.columns(3)
    with c1:
        render_kpi_card("Safety Score", "98 / 100", subtitle="Low Strike Risk", delta="● Compliant")
    with c2:
        render_kpi_card("Reused Content", "Zero Flags", subtitle="Original Narration", delta="● Passing")
    with c3:
        render_kpi_card("Fair Use Audit", "Enforced", subtitle="Transformative Pacing", delta="● Active")

    st.write("")
    col1, col2 = st.columns([3, 2])

    with col1:
        st.subheader("🛡️ Automated Compliance Checks")
        
        if st.button("🔍 Run Monetization Audit (Placeholder)"):
            with st.spinner("Running compliance auditor..."):
                res = fetch_api("agents/monetization_guardian/run", method="POST", payload={"strict_mode": True})
                if res.get("success"):
                    st.success("Monetization Guardian completed safety check.")
                    st.json(res["data"])
                else:
                    st.error(f"Audit failed: {res.get('error')}")

        st.caption("Active safety rules evaluated before rendering and publishing:")

        rules = [
            {
                "rule": "Broadcast Footage Limit",
                "desc": "No raw TV broadcast clips (e.g. Sky, Premier League Productions) longer than 3.5 seconds.",
                "status": "PASS"
            },
            {
                "rule": "Mandatory Original Audio Layer",
                "desc": "Original AI or human voiceover commentary must be present continuously on the master track.",
                "status": "PASS"
            },
            {
                "rule": "Commercial Music Guard",
                "desc": "Rejects all licensed commercial tracks. Recommends royalty-free or platform sound library.",
                "status": "PASS"
            },
            {
                "rule": "Transformative Analysis Standard",
                "desc": "Tactical arrows, player tracking circles, or stats overlay required on third-party clips.",
                "status": "PASS"
            }
        ]

        for r in rules:
            st.markdown(
                f"""
                <div class="ff-card">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        <strong style="color:#F8FAFC;">{r['rule']}</strong>
                        <span class="badge-ready">{r['status']}</span>
                    </div>
                    <p style="color:#94A3B8; font-size:0.85rem; margin-top:6px;">{r['desc']}</p>
                </div>
                """,
                unsafe_allow_html=True
            )

    with col2:
        st.subheader("📜 Fair Use Guidelines")
        st.markdown(
            """
            <div class="ff-card">
                <h4 style="color:#00FF87; margin-top:0;">Football Fair Use Doctrine</h4>
                <p style="color:#94A3B8; font-size:0.85rem;">
                    Football leagues (Premier League, UEFA, La Liga) aggressively issue automated Content ID claims.
                </p>
                <div style="color:#CBD5E1; font-size:0.85rem; line-height: 1.6;">
                    ✅ <strong>Transformative Use:</strong> Video must critique, analyze, or educate.<br>
                    ✅ <strong>Cropping & Zooming:</strong> Re-framed 9:16 layout alters broadcast identity.<br>
                    ✅ <strong>Audio Priority:</strong> Commentary voiceover must dominate audio levels.<br>
                    ❌ <strong>Prohibited:</strong> Full goal replays without commentary or analysis.
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )
