"""
FootyFlow AI - Content Studio Page
Script Generation Agent, 3-second viral hook design, and Voiceover narration setup.
"""
import streamlit as st
from dashboard.components import render_page_header, fetch_api


def render_content_studio_page():
    render_page_header(
        title="Content Studio",
        subtitle="Script Generation & Voiceover agents crafting high-retention short-form narratives.",
        badge="Agents: Script + Voice (Placeholder)"
    )

    tab1, tab2 = st.tabs(["📝 Script Studio", "🎙️ Voice Synthesis"])

    with tab1:
        col1, col2 = st.columns([3, 2])

        with col1:
            st.subheader("Script Crafting & Review")

            topic_selected = st.selectbox(
                "Source Research Topic",
                [
                    "Why Real Madrid's Diamond Midfield Dismantled the Press",
                    "The $100M Wonderkid Dominating Bundesliga Duels",
                    "The Premier League Title Race Decided by Set Pieces?"
                ]
            )

            # Placeholder trigger button
            if st.button("✨ Generate AI Script (Placeholder)"):
                with st.spinner("Invoking Script Generation Agent..."):
                    res = fetch_api(
                        "agents/script_generation/run",
                        method="POST",
                        payload={"topic": topic_selected}
                    )
                    if res.get("success"):
                        st.success("✅ Script Generation Agent executed in placeholder mode.")
                        st.json(res["data"])
                    else:
                        st.error(f"Execution failed: {res.get('error')}")

            # Script Form
            hook_input = st.text_input(
                "🎯 3-Second Viral Hook",
                value="Nobody is talking about the secret tactical shift that just saved Arsenal's season..."
            )
            
            body_input = st.text_area(
                "📜 Script Body (30-60s Narration)",
                value="Look at this pass map from yesterday. While every defender was drawn towards the right flank, Saliba quietly stepped 15 yards higher into midfield, suffocating the transition before it even started. Modern managers aren't just defending space anymore; they're baiting the counter-attack to spring their own trap.",
                height=180
            )

            cta_input = st.text_input(
                "📣 Closing Call to Action (CTA)",
                value="Is this tactical genius or pure luck? Drop your take below and subscribe for daily tactics."
            )

            # Word count & timing estimator
            word_count = len(f"{hook_input} {body_input} {cta_input}".split())
            estimated_duration = round(word_count / 2.5)  # approx 150 words per min = 2.5 words/sec

            st.caption(f"📊 Total Words: **{word_count}** | Estimated Duration: **{estimated_duration}s** (Target: 30-55s for vertical video)")

        with col2:
            st.subheader("Platform Optimization")
            platform = st.radio("Target Destination", ["YouTube Shorts", "Instagram Reels", "TikTok"], horizontal=True)
            tone = st.selectbox("Commentary Tone", ["High-Energy Analytical", "Storytelling / Drama", "Hype / Debate Starter"])
            
            st.markdown(
                """
                <div class="ff-card">
                    <strong style="color:#00FF87;">Retention Rule Checklist:</strong>
                    <ul style="color:#94A3B8; font-size:0.85rem; margin-top:8px; padding-left:18px;">
                        <li>First 3 seconds must create an open curiosity loop.</li>
                        <li>Change visual or pace every 3-4 seconds.</li>
                        <li>Keep runtime under 58 seconds to qualify as a Short.</li>
                        <li>Include clear binary debate question in the CTA.</li>
                    </ul>
                </div>
                """,
                unsafe_allow_html=True
            )

            if st.button("Save Script Draft"):
                payload = {
                    "title": topic_selected,
                    "hook": hook_input,
                    "script_body": body_input,
                    "call_to_action": cta_input,
                    "target_platform": platform.lower().replace(" ", "_"),
                    "duration_estimate_sec": estimated_duration
                }
                res = fetch_api("content/items", method="POST", payload=payload)
                if res.get("success"):
                    st.success("Draft saved to SQLite database!")
                else:
                    st.error(f"Error saving draft: {res.get('error')}")

    with tab2:
        st.subheader("🎙️ Voice Generation Agent Setup")
        st.caption("Configures text-to-speech commentary and acoustic parameters.")

        vc1, vc2 = st.columns(2)
        with vc1:
            st.selectbox("Commentator Voice Persona", ["British Matchday Commentator (Male)", "Broadcast Analyst (Female)", "High-Octane Hype (Male)"])
            st.slider("Speech Speed Multiplier", 0.9, 1.3, 1.15, 0.05)
            st.slider("Commentary Energy Level", 1, 10, 8)
        with vc2:
            st.markdown(
                """
                <div class="ff-card">
                    <span class="badge-placeholder">Voice Engine: Standby</span>
                    <p style="color:#94A3B8; font-size:0.85rem; margin-top:10px;">
                        The Voice Generation Agent is scheduled for full audio pipeline implementation in Phase 3.
                        It will support local open-source TTS models (e.g. Edge TTS, Coqui) with fallback to external cloud providers.
                    </p>
                </div>
                """,
                unsafe_allow_html=True
            )
            if st.button("Synthesize Test Audio (Placeholder)"):
                res = fetch_api("agents/voice_generation/run", method="POST", payload={})
                if res.get("success"):
                    st.info("Voice synthesis placeholder responded successfully.")
                    st.json(res["data"])
