"""
FootyFlow AI - Content Studio Page (Phase 4 - Operational)
Autonomous vertical scriptwriter crafting high-retention 30s, 45s, and 60s football narratives
with 3-second hooks, verified claims, rumour qualifications, and paired visual directions.
"""
import streamlit as st
from dashboard.components import render_page_header, render_kpi_card, fetch_api


def render_content_studio_page():
    render_page_header(
        title="Content Studio",
        subtitle="AI Scriptwriter Agent transforming approved football research into high-retention 9:16 vertical scripts.",
        badge="Phase 4: Operational"
    )

    tab1, tab2 = st.tabs(["📝 Script Studio", "🎙️ Voice Synthesis (Phase 5 Placeholder)"])

    with tab1:
        # Fetch operational telemetry & approved topics
        agent_res = fetch_api("agents/script_generation/run", method="POST", payload={"action": "query"})
        scripts_res = fetch_api("scripts?limit=50")
        approved_topics_res = fetch_api("research/topics?approval_status=approved&limit=50")

        telemetry = agent_res.get("data", {}).get("result", {}) if agent_res.get("success") else {}
        scripts_list = scripts_res.get("data", []) if scripts_res.get("success") else []
        approved_topics = approved_topics_res.get("data", []) if approved_topics_res.get("success") else []

        # KPI Tiles
        k1, k2, k3, k4 = st.columns(4)
        with k1:
            render_kpi_card(
                title="APPROVED TOPICS",
                value=str(len(approved_topics)),
                subtitle="Ready for Scripting"
            )
        with k2:
            render_kpi_card(
                title="TOTAL SCRIPTS",
                value=str(len(scripts_list)),
                subtitle="Generated in DB"
            )
        with k3:
            approved_count = sum(1 for s in scripts_list if s.get("approval_status") == "approved")
            render_kpi_card(
                title="APPROVED SCRIPTS",
                value=str(approved_count),
                subtitle="Cleared for Voice/Video"
            )
        with k4:
            draft_count = sum(1 for s in scripts_list if s.get("approval_status") == "draft")
            render_kpi_card(
                title="DRAFT SCRIPTS",
                value=str(draft_count),
                subtitle="Awaiting Review"
            )

        st.markdown("<br>", unsafe_allow_html=True)

        # -------------------------------------------------------------
        # Section 1: Script Generator Control Panel
        # -------------------------------------------------------------
        st.markdown("### 🎬 Generate Vertical Script")
        
        with st.container():
            st.markdown(
                """
                <div style="background: #111827; border: 1px solid #1E293B; border-radius: 8px; padding: 20px; margin-bottom: 25px;">
                """,
                unsafe_allow_html=True
            )

            if not approved_topics:
                st.warning(
                    "⚠️ No approved research topics available. "
                    "Visit the **Research** section in the navigation menu to approve discovered storylines before generating scripts."
                )
            else:
                col_topic, col_opts = st.columns([3, 2])

                with col_topic:
                    topic_options = {
                        f"[{t.get('category')}] {t.get('title')} (Trend: {t.get('trend_score', 7.5)})": t.get("id")
                        for t in approved_topics
                    }
                    selected_label = st.selectbox(
                        "Select Approved Research Topic",
                        options=list(topic_options.keys()),
                        index=0
                    )
                    selected_topic_id = topic_options[selected_label]

                    # Show brief details of selected topic
                    selected_topic_data = next((t for t in approved_topics if t.get("id") == selected_topic_id), None)
                    if selected_topic_data:
                        verif = selected_topic_data.get("verification_status", "unverified")
                        is_rum = selected_topic_data.get("is_rumour", 0)
                        rumour_tag = "🔴 Transfer Speculation" if is_rum else "🟢 Confirmed Facts"
                        st.caption(f"Status: **{rumour_tag}** • Verification: `{verif}` • Competition: **{selected_topic_data.get('competition', 'General')}**")

                with col_opts:
                    c_dur, c_tone = st.columns(2)
                    with c_dur:
                        duration_choice = st.radio(
                            "Target Duration",
                            options=[30, 45, 60],
                            index=1,
                            format_func=lambda x: f"{x}s ({'Short' if x == 30 else ('Medium' if x == 45 else 'Long')})"
                        )
                    with c_tone:
                        tone_choice = st.selectbox(
                            "Storytelling Tone",
                            options=[
                                "Conversational & Engaging",
                                "Tactical & Analytical",
                                "High-Energy Hype",
                                "Dramatic Retrospective"
                            ],
                            index=0
                        )

                    force_template = st.checkbox("Deterministic Fallback (Bypass Ollama)", value=False)

                instructions = st.text_input(
                    "Optional Creative Prompt / Focus Angle",
                    placeholder="e.g. Emphasize midfield transition speed or compare with last season's stats"
                )

                if st.button("✨ Generate AI Script", type="primary", use_container_width=True):
                    with st.spinner("AI Scriptwriter Agent crafting 3-second hook, pacing, and visual directions..."):
                        payload = {
                            "topic_id": selected_topic_id,
                            "duration_target_sec": duration_choice,
                            "tone": tone_choice,
                            "force_heuristic": force_template
                        }
                        gen_res = fetch_api("scripts/generate", method="POST", payload=payload)
                        if gen_res.get("success"):
                            st.success(f"✅ Generated {duration_choice}s script: '{gen_res['data']['title']}' ({gen_res['data']['word_count']} words)!")
                            st.rerun()
                        else:
                            st.error(f"Script generation failed: {gen_res.get('error')}")

            st.markdown("</div>", unsafe_allow_html=True)

        # -------------------------------------------------------------
        # Section 2: Generated Scripts Library & Review
        # -------------------------------------------------------------
        st.markdown("### 📚 Script Library & Scene Direction")

        if not scripts_list:
            st.info("No scripts have been generated yet. Select an approved research topic above to create your first script.")
        else:
            # Filters
            f_col1, f_col2 = st.columns([1, 1])
            with f_col1:
                status_filter = st.selectbox("Filter by Approval Status", ["All", "Draft", "Approved", "Rejected"], index=0)
            with f_col2:
                duration_filter = st.selectbox("Filter by Duration", ["All", "30s", "45s", "60s"], index=0)

            filtered_scripts = scripts_list
            if status_filter != "All":
                filtered_scripts = [s for s in filtered_scripts if s.get("approval_status") == status_filter.lower()]
            if duration_filter != "All":
                dur_num = int(duration_filter.replace("s", ""))
                filtered_scripts = [s for s in filtered_scripts if s.get("duration_target_sec") == dur_num]

            st.caption(f"Showing **{len(filtered_scripts)}** scripts")

            for s in filtered_scripts:
                s_id = s.get("id")
                status = s.get("approval_status", "draft").upper()
                status_color = "#00FF87" if status == "APPROVED" else ("#FF4D4D" if status == "REJECTED" else "#FFB703")
                duration_sec = s.get("duration_target_sec", 45)
                words = s.get("word_count", 0)
                est_time = s.get("estimated_duration_sec", 45.0)
                is_rumour = bool(s.get("is_rumour", 0))

                with st.expander(f"📄 {s.get('title')} ({duration_sec}s • {words}w) — [{status}]", expanded=False):
                    # Header badges
                    b1, b2, b3, b4 = st.columns([2, 1, 1, 2])
                    with b1:
                        st.markdown(
                            f"<span style='background: rgba({ '0,255,135' if status == 'APPROVED' else ('255,77,77' if status == 'REJECTED' else '255,183,3') }, 0.15); "
                            f"color: {status_color}; border: 1px solid {status_color}; padding: 3px 8px; border-radius: 4px; font-weight: 700; font-size: 0.8rem;'>"
                            f"● {status}</span> "
                            f"<span style='background: #1E293B; color: #94A3B8; padding: 3px 8px; border-radius: 4px; font-size: 0.8rem;'>"
                            f"⏱️ {duration_sec}s target ({est_time}s audio)</span>",
                            unsafe_allow_html=True
                        )
                    with b2:
                        st.markdown(f"**Words:** `{words}`")
                    with b3:
                        st.markdown(f"**Version:** `v{s.get('version', 1)}`")
                    with b4:
                        rumour_badge = "🔴 Transfer Speculation" if is_rumour else "🟢 Confirmed Facts"
                        st.markdown(f"**Factual Basis:** {rumour_badge}")

                    st.markdown("<hr style='margin: 10px 0; border-color: #1E293B;'>", unsafe_allow_html=True)

                    # 3-Second Hook Callout
                    st.markdown(
                        f"""
                        <div style="background: rgba(0, 255, 135, 0.08); border-left: 4px solid #00FF87; padding: 12px 16px; border-radius: 4px; margin-bottom: 15px;">
                            <div style="color: #00FF87; font-size: 0.75rem; font-weight: 700; text-transform: uppercase;">⚡ 3-SECOND VIRAL HOOK</div>
                            <div style="color: #F8FAFC; font-size: 1.05rem; font-weight: 600; margin-top: 4px;">"{s.get('hook')}"</div>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )

                    # Script Segments View
                    tab_script, tab_visuals, tab_sources, tab_policy = st.tabs([
                        "📜 Spoken Narration",
                        "🎨 Visual Directions",
                        "🔗 Sources & Evidence",
                        "🛡️ Policy Warnings"
                    ])

                    with tab_script:
                        st.markdown("#### Full Spoken Voiceover Narration")
                        st.text_area("Transcript", value=s.get("full_narration", ""), height=130, key=f"trans_{s_id}", disabled=True)

                        # Segment Breakdown
                        st.markdown("#### Segment Breakdown")
                        segments = s.get("segments", [])
                        for seg in segments:
                            s_name = seg.get("segment_name", "segment").replace("_", " ").title()
                            s_text = seg.get("text", "")
                            s_sec = seg.get("est_seconds", 0)
                            st.markdown(f"**{s_name}** (`~{s_sec}s`): {s_text}")

                    with tab_visuals:
                        st.markdown("#### Segment-by-Segment Visual Directions")
                        st.caption("Visual suggestions for the render engine. Strict rule: Uses diagrams, stat badges, and graphics. No raw copyrighted TV broadcasts.")
                        
                        v_dirs = s.get("visual_directions", [])
                        for vd in v_dirs:
                            v_idx = vd.get("segment_idx", 1)
                            v_type = vd.get("visual_type", "Graphic")
                            v_desc = vd.get("visual_description", "")
                            v_text = vd.get("on_screen_text", "")
                            v_trans = vd.get("transition", "Cut")
                            v_dur = vd.get("approx_duration_sec", 3.0)

                            st.markdown(
                                f"""
                                <div style="background: #111827; border: 1px solid #1E293B; border-radius: 6px; padding: 10px 14px; margin-bottom: 10px;">
                                    <div style="display: flex; justify-content: space-between;">
                                        <span style="color: #00FF87; font-weight: 700; font-size: 0.85rem;">SCENE {v_idx}: {v_type}</span>
                                        <span style="color: #94A3B8; font-size: 0.8rem;">⏱️ ~{v_dur}s • {v_trans}</span>
                                    </div>
                                    <div style="color: #E2E8F0; font-size: 0.9rem; margin-top: 6px;"><strong>Art Direction:</strong> {v_desc}</div>
                                    <div style="color: #38BDF8; font-size: 0.85rem; margin-top: 4px;"><strong>On-Screen Text:</strong> <code>{v_text}</code></div>
                                </div>
                                """,
                                unsafe_allow_html=True
                            )

                    with tab_sources:
                        st.markdown("#### Source Attribution & Fact Verification")
                        sources = s.get("sources", [])
                        if sources:
                            for src in sources:
                                name = src.get("name", "Reputable Sports Media")
                                url = src.get("url", "#")
                                pub = src.get("pub_date", "")
                                st.markdown(f"- 🌐 **{name}**: [{url}]({url}) • `{pub}`")
                        else:
                            st.caption("Derived from verified research topic claim evidence.")

                        val = s.get("validation_results", {})
                        if val:
                            st.markdown("#### Automated Script Validation")
                            val_passed = val.get("passed", True)
                            val_badge = "✅ Passed Quality Checks" if val_passed else "⚠️ Validation Warnings"
                            st.markdown(f"**Status:** {val_badge}")
                            for w in val.get("warnings", []):
                                st.caption(f"• ⚠️ {w}")

                    with tab_policy:
                        st.markdown("#### Platform Policy Intelligence Screening")
                        pol_flags = s.get("policy_warnings", [])
                        if pol_flags:
                            for pf in pol_flags:
                                p_sev = pf.get("severity", "info").upper()
                                p_title = pf.get("title", "Policy Notice")
                                p_notice = pf.get("notice", "")
                                p_guidance = pf.get("guidance", "")
                                st.markdown(
                                    f"""
                                    <div style="background: rgba(255, 183, 3, 0.1); border-left: 3px solid #FFB703; padding: 8px 12px; margin-bottom: 8px; border-radius: 4px;">
                                        <span style="color: #FFB703; font-weight: 700; font-size: 0.8rem;">● {p_sev}: {p_title}</span>
                                        <div style="color: #F1F5F9; font-size: 0.85rem; margin-top: 2px;">{p_notice}</div>
                                        <div style="color: #94A3B8; font-size: 0.8rem; margin-top: 2px;"><em>Guidance: {p_guidance}</em></div>
                                    </div>
                                    """,
                                    unsafe_allow_html=True
                                )
                        else:
                            st.success("✅ No policy violations or copyright concerns flagged.")

                    # Action Buttons
                    st.markdown("<hr style='margin: 12px 0; border-color: #1E293B;'>", unsafe_allow_html=True)
                    act_col1, act_col2, act_col3 = st.columns([1, 1, 2])

                    with act_col1:
                        if status != "APPROVED":
                            if st.button("✅ Approve Script", key=f"app_{s_id}", use_container_width=True):
                                res = fetch_api(f"scripts/{s_id}/status", method="PATCH", payload={"approval_status": "approved"})
                                if res.get("success"):
                                    st.success(f"Script #{s_id} approved!")
                                    st.rerun()
                                else:
                                    st.error(f"Approval failed: {res.get('error')}")

                    with act_col2:
                        if status != "REJECTED":
                            if st.button("❌ Reject Script", key=f"rej_{s_id}", use_container_width=True):
                                res = fetch_api(f"scripts/{s_id}/status", method="PATCH", payload={"approval_status": "rejected"})
                                if res.get("success"):
                                    st.warning(f"Script #{s_id} rejected.")
                                    st.rerun()
                                else:
                                    st.error(f"Rejection failed: {res.get('error')}")

                    with act_col3:
                        with st.popover("🔄 Regenerate Script"):
                            regen_dur = st.selectbox("New Duration", [30, 45, 60], index=[30, 45, 60].index(duration_sec), key=f"reg_dur_{s_id}")
                            regen_inst = st.text_input("Adjustment Note", placeholder="e.g. Sharpen the hook", key=f"reg_note_{s_id}")
                            if st.button("Confirm Regeneration", key=f"reg_btn_{s_id}"):
                                with st.spinner("Regenerating script and updating version..."):
                                    res = fetch_api(
                                        f"scripts/{s_id}/regenerate",
                                        method="POST",
                                        payload={"duration_target_sec": regen_dur, "instructions": regen_inst}
                                    )
                                    if res.get("success"):
                                        st.success(f"Script regenerated to v{res['data']['version']}!")
                                        st.rerun()
                                    else:
                                        st.error(f"Regeneration failed: {res.get('error')}")

    with tab2:
        st.markdown("### 🎙️ Voice Synthesis Agent (Phase 5)")
        st.info(
            "Voice Generation Agent is scheduled for Phase 5. "
            "It will take approved scripts from Phase 4 and synthesize natural, dynamic commentary audio using local/open-source TTS engines."
        )
