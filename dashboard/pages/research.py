"""
FootyFlow AI - Research Page
Scouts viral football storylines, match stats, and tactical moments.
"""
import streamlit as st
from dashboard.components import render_page_header, fetch_api


def render_research_page():
    render_page_header(
        title="Football Research Agent",
        subtitle="Discovers trending match narratives, stats, rivalries, and tactical breakthroughs.",
        badge="Agent: Research (Placeholder)"
    )

    col1, col2 = st.columns([2, 1])

    with col1:
        st.subheader("📰 Researched Topics Queue")
        
        # Trigger placeholder agent execution
        if st.button("⚡ Run Research Scout (Placeholder)"):
            with st.spinner("Executing Research Agent placeholder..."):
                res = fetch_api("agents/football_research/run", method="POST", payload={"monitored_leagues": ["Premier League", "UCL"]})
                if res.get("success"):
                    st.success("✅ Research Agent executed successfully in placeholder mode.")
                    st.json(res["data"])
                else:
                    st.error(f"Execution failed: {res.get('error')}")

        st.write("")
        st.caption("Topics discovered and queued for scriptwriting:")

        # Fetch topics from API or show default seed list
        topics_res = fetch_api("content/topics")
        if topics_res.get("success") and len(topics_res["data"]) > 0:
            for item in topics_res["data"]:
                st.markdown(
                    f"""
                    <div class="ff-card">
                        <div style="display:flex; justify-content:space-between;">
                            <strong style="color:#F8FAFC; font-size:1.05rem;">{item.get('title')}</strong>
                            <span class="badge-ready">Score: {item.get('trend_score', 8.0)}</span>
                        </div>
                        <p style="color:#94A3B8; font-size:0.85rem; margin-top:6px;">{item.get('summary', 'No summary.')}</p>
                        <span class="badge-platform">{item.get('competition', 'General')}</span>
                        <span class="ff-capability-pill">{item.get('category', 'Tactics')}</span>
                    </div>
                    """,
                    unsafe_allow_html=True
                )
        else:
            # Seed display
            sample_topics = [
                {
                    "title": "Why Real Madrid's Diamond Midfield Dismantled the Press",
                    "competition": "Champions League",
                    "category": "Tactical Breakdown",
                    "score": 9.4,
                    "desc": "Analysis of the asymmetrical overload that bypassed the low block."
                },
                {
                    "title": "The $100M Wonderkid Dominating Bundesliga Duels",
                    "competition": "Bundesliga",
                    "category": "Player Profile",
                    "score": 8.8,
                    "desc": "Physicality and progression stats compared against Europe's top 5 leagues."
                },
                {
                    "title": "The Premier League Title Race Decided by Set Pieces?",
                    "competition": "Premier League",
                    "category": "Statistical Anomaly",
                    "score": 8.6,
                    "desc": "How dead-ball xG has swung 14 points in the last 6 fixtures."
                }
            ]
            for t in sample_topics:
                st.markdown(
                    f"""
                    <div class="ff-card">
                        <div style="display:flex; justify-content:space-between;">
                            <strong style="color:#F8FAFC; font-size:1.05rem;">{t['title']}</strong>
                            <span class="badge-ready">Score: {t['score']} / 10</span>
                        </div>
                        <p style="color:#94A3B8; font-size:0.85rem; margin-top:6px;">{t['desc']}</p>
                        <span class="badge-platform">{t['competition']}</span>
                        <span class="ff-capability-pill">{t['category']}</span>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

    with col2:
        st.subheader("➕ Add Custom Topic")
        with st.form("add_custom_topic_form"):
            topic_title = st.text_input("Topic Headline", placeholder="e.g. Haaland's Off-the-ball Movement")
            competition = st.selectbox("League / Cup", ["Premier League", "Champions League", "La Liga", "Serie A", "World Cup"])
            category = st.selectbox("Category", ["Tactics / Analysis", "Transfer Buzz", "Player Profile", "Match Recap", "Controversy"])
            trend_score = st.slider("Trend Score", 1.0, 10.0, 8.5)
            summary = st.text_area("Key Story Notes", placeholder="Short bullet points...")
            
            submit = st.form_submit_button("Queue for Scripting")
            if submit:
                if topic_title.strip():
                    payload = {
                        "title": topic_title,
                        "competition": competition,
                        "category": category,
                        "trend_score": trend_score,
                        "summary": summary
                    }
                    res = fetch_api("content/topics", method="POST", payload=payload)
                    if res.get("success"):
                        st.success("Topic queued for Script Generation Agent!")
                        st.rerun()
                    else:
                        st.error(f"Failed to queue topic: {res.get('error')}")
                else:
                    st.warning("Please enter a topic headline.")
