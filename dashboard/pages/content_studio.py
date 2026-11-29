"""
FootyFlow AI - Content Studio Page (Phase 5 - Operational)
Autonomous vertical scriptwriting and dual-mode voice narration studio.
Supports high-retention 30s/45s/60s scripts, AI commentary narration (Edge-TTS + SAPI5),
and creator personal voice recording & upload.
"""
import base64
import streamlit as st
from dashboard.components import (
    render_page_header,
    render_kpi_card,
    fetch_api,
    upload_file_api,
    BACKEND_API_BASE,
)


def render_content_studio_page():
    render_page_header(
        title="Content Studio",
        subtitle="Script Generation & Voiceover agents crafting high-retention short-form football narratives.",
        badge="Phase 5: Operational"
    )

    tab1, tab2 = st.tabs(["📝 Script Studio", "🎙️ Voice Studio (AI & Personal)"])

    # =========================================================================
    # TAB 1: SCRIPT STUDIO
    # =========================================================================
    with tab1:
        # Fetch operational telemetry & approved topics
        agent_res = fetch_api("agents/script_generation/run", method="POST", payload={"action": "query"})
        scripts_res = fetch_api("scripts?limit=50")
        approved_topics_res = fetch_api("research/topics?approval_status=approved&limit=50")

        scripts_list = scripts_res.get("data", []) if scripts_res.get("success") else []
        approved_topics = approved_topics_res.get("data", []) if approved_topics_res.get("success") else []

        # KPI Tiles
        k1, k2, k3, k4 = st.columns(4)
        with k1:
            render_kpi_card(title="APPROVED TOPICS", value=str(len(approved_topics)), subtitle="Ready for Scripting")
        with k2:
            render_kpi_card(title="TOTAL SCRIPTS", value=str(len(scripts_list)), subtitle="Generated in DB")
        with k3:
            approved_count = sum(1 for s in scripts_list if s.get("approval_status") == "approved")
            render_kpi_card(title="APPROVED SCRIPTS", value=str(approved_count), subtitle="Cleared for Voice/Video")
        with k4:
            draft_count = sum(1 for s in scripts_list if s.get("approval_status") == "draft")
            render_kpi_card(title="DRAFT SCRIPTS", value=str(draft_count), subtitle="Awaiting Review")

        st.markdown("<br>", unsafe_allow_html=True)

        # Section 1: Script Generator Control Panel
        st.markdown("### 🎬 Generate Vertical Script")
        with st.container():
            st.markdown('<div style="background: #111827; border: 1px solid #1E293B; border-radius: 8px; padding: 20px; margin-bottom: 25px;">', unsafe_allow_html=True)

            if not approved_topics:
                st.warning("⚠️ No approved research topics available. Visit the **Research** section to approve discovered storylines before generating scripts.")
            else:
                col_topic, col_opts = st.columns([3, 2])

                with col_topic:
                    topic_options = {
                        f"[{t.get('category')}] {t.get('title')} (Trend: {t.get('trend_score', 7.5)})": t.get("id")
                        for t in approved_topics
                    }
                    selected_label = st.selectbox("Select Approved Research Topic", options=list(topic_options.keys()), index=0)
                    selected_topic_id = topic_options[selected_label]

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
                            options=["Conversational & Engaging", "Tactical & Analytical", "High-Energy Hype", "Dramatic Retrospective"],
                            index=0
                        )

                    force_template = st.checkbox("Deterministic Fallback (Bypass Ollama)", value=False)

                instructions = st.text_input("Optional Creative Prompt / Focus Angle", placeholder="e.g. Emphasize midfield transition speed or compare with last season's stats")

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

        # Section 2: Generated Scripts Library & Review
        st.markdown("### 📚 Script Library & Scene Direction")
        if not scripts_list:
            st.info("No scripts have been generated yet. Select an approved research topic above to create your first script.")
        else:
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

                    st.markdown(
                        f"""
                        <div style="background: rgba(0, 255, 135, 0.08); border-left: 4px solid #00FF87; padding: 12px 16px; border-radius: 4px; margin-bottom: 15px;">
                            <div style="color: #00FF87; font-size: 0.75rem; font-weight: 700; text-transform: uppercase;">⚡ 3-SECOND VIRAL HOOK</div>
                            <div style="color: #F8FAFC; font-size: 1.05rem; font-weight: 600; margin-top: 4px;">"{s.get('hook')}"</div>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )

                    tab_script, tab_visuals, tab_sources, tab_policy = st.tabs([
                        "📜 Spoken Narration", "🎨 Visual Directions", "🔗 Sources & Evidence", "🛡️ Policy Warnings"
                    ])

                    with tab_script:
                        st.text_area("Transcript", value=s.get("full_narration", ""), height=130, key=f"trans_{s_id}", disabled=True)
                        st.markdown("#### Segment Breakdown")
                        for seg in s.get("segments", []):
                            s_name = seg.get("segment_name", "segment").replace("_", " ").title()
                            st.markdown(f"**{s_name}** (`~{seg.get('est_seconds', 0)}s`): {seg.get('text', '')}")

                    with tab_visuals:
                        st.caption("Visual suggestions for render engine. No raw broadcast footage.")
                        for vd in s.get("visual_directions", []):
                            st.markdown(
                                f"""
                                <div style="background: #111827; border: 1px solid #1E293B; border-radius: 6px; padding: 10px 14px; margin-bottom: 10px;">
                                    <div style="display: flex; justify-content: space-between;">
                                        <span style="color: #00FF87; font-weight: 700; font-size: 0.85rem;">SCENE {vd.get('segment_idx', 1)}: {vd.get('visual_type')}</span>
                                        <span style="color: #94A3B8; font-size: 0.8rem;">⏱️ ~{vd.get('approx_duration_sec')}s • {vd.get('transition')}</span>
                                    </div>
                                    <div style="color: #E2E8F0; font-size: 0.9rem; margin-top: 6px;"><strong>Art Direction:</strong> {vd.get('visual_description')}</div>
                                    <div style="color: #38BDF8; font-size: 0.85rem; margin-top: 4px;"><strong>On-Screen Text:</strong> <code>{vd.get('on_screen_text')}</code></div>
                                </div>
                                """,
                                unsafe_allow_html=True
                            )

                    with tab_sources:
                        for src in s.get("sources", []):
                            st.markdown(f"- 🌐 **{src.get('name')}**: [{src.get('url')}]({src.get('url')}) • `{src.get('pub_date')}`")
                        val = s.get("validation_results", {})
                        if val:
                            st.markdown("#### Automated Script Validation")
                            st.markdown(f"**Status:** {'✅ Passed Quality Checks' if val.get('passed', True) else '⚠️ Validation Warnings'}")
                            for w in val.get("warnings", []):
                                st.caption(f"• ⚠️ {w}")

                    with tab_policy:
                        pol_flags = s.get("policy_warnings", [])
                        if pol_flags:
                            for pf in pol_flags:
                                st.markdown(
                                    f"""
                                    <div style="background: rgba(255, 183, 3, 0.1); border-left: 3px solid #FFB703; padding: 8px 12px; margin-bottom: 8px; border-radius: 4px;">
                                        <span style="color: #FFB703; font-weight: 700; font-size: 0.8rem;">● {pf.get('severity', 'info').upper()}: {pf.get('title')}</span>
                                        <div style="color: #F1F5F9; font-size: 0.85rem; margin-top: 2px;">{pf.get('notice')}</div>
                                        <div style="color: #94A3B8; font-size: 0.8rem; margin-top: 2px;"><em>Guidance: {pf.get('guidance')}</em></div>
                                    </div>
                                    """,
                                    unsafe_allow_html=True
                                )
                        else:
                            st.success("✅ No policy violations or copyright concerns flagged.")

                    st.markdown("<hr style='margin: 12px 0; border-color: #1E293B;'>", unsafe_allow_html=True)
                    act_col1, act_col2, act_col3 = st.columns([1, 1, 2])
                    with act_col1:
                        if status != "APPROVED":
                            if st.button("✅ Approve Script", key=f"app_{s_id}", use_container_width=True):
                                res = fetch_api(f"scripts/{s_id}/status", method="PATCH", payload={"approval_status": "approved"})
                                if res.get("success"):
                                    st.success(f"Script #{s_id} approved!")
                                    st.rerun()
                    with act_col2:
                        if status != "REJECTED":
                            if st.button("❌ Reject Script", key=f"rej_{s_id}", use_container_width=True):
                                res = fetch_api(f"scripts/{s_id}/status", method="PATCH", payload={"approval_status": "rejected"})
                                if res.get("success"):
                                    st.warning(f"Script #{s_id} rejected.")
                                    st.rerun()
                    with act_col3:
                        with st.popover("🔄 Regenerate Script"):
                            regen_dur = st.selectbox("New Duration", [30, 45, 60], index=[30, 45, 60].index(duration_sec), key=f"reg_dur_{s_id}")
                            regen_inst = st.text_input("Adjustment Note", placeholder="e.g. Sharpen the hook", key=f"reg_note_{s_id}")
                            if st.button("Confirm Regeneration", key=f"reg_btn_{s_id}"):
                                with st.spinner("Regenerating script and updating version..."):
                                    res = fetch_api(f"scripts/{s_id}/regenerate", method="POST", payload={"duration_target_sec": regen_dur, "instructions": regen_inst})
                                    if res.get("success"):
                                        st.success(f"Script regenerated to v{res['data']['version']}!")
                                        st.rerun()

    # =========================================================================
    # TAB 2: VOICE STUDIO (OPERATIONAL - PHASE 5)
    # =========================================================================
    with tab2:
        st.markdown("### 🎙️ Football Voice Studio")
        st.caption("Produce high-quality broadcast voiceover narration using AI synthesis or your personal voice recording.")

        # Telemetry & Approved Scripts
        voice_telemetry_res = fetch_api("agents/voice_generation/run", method="POST", payload={"action": "query"})
        approved_scripts_res = fetch_api("scripts?approval_status=approved&limit=50")
        all_audio_assets_res = fetch_api("voice/assets?limit=50")
        voices_res = fetch_api("voice/voices")

        approved_scripts = approved_scripts_res.get("data", []) if approved_scripts_res.get("success") else []
        audio_assets = all_audio_assets_res.get("data", []) if all_audio_assets_res.get("success") else []
        available_voices = voices_res.get("data", []) if voices_res.get("success") else []

        # Voice KPI Tiles
        vk1, vk2, vk3, vk4 = st.columns(4)
        with vk1:
            render_kpi_card(title="APPROVED SCRIPTS", value=str(len(approved_scripts)), subtitle="Ready for Voicing")
        with vk2:
            render_kpi_card(title="TOTAL AUDIO ASSETS", value=str(len(audio_assets)), subtitle="Master Tracks in DB")
        with vk3:
            ai_count = sum(1 for a in audio_assets if a.get("narration_method") == "ai_generated")
            render_kpi_card(title="AI VOICE TRACKS", value=str(ai_count), subtitle="Edge-TTS / SAPI5")
        with vk4:
            rec_count = sum(1 for a in audio_assets if a.get("narration_method") in ["own_voice_recording", "own_voice_upload"])
            render_kpi_card(title="PERSONAL RECORDINGS", value=str(rec_count), subtitle="Creator Voice Tracks")

        st.markdown("<br>", unsafe_allow_html=True)

        # -------------------------------------------------------------
        # Section A: Voice Creation & Recording Studio
        # -------------------------------------------------------------
        st.markdown("### 🎧 Create Voice Narration Track")

        with st.container():
            st.markdown('<div style="background: #111827; border: 1px solid #1E293B; border-radius: 8px; padding: 20px; margin-bottom: 25px;">', unsafe_allow_html=True)

            if not approved_scripts:
                st.warning("⚠️ No approved scripts available for voice generation. Approve a script in the **Script Studio** tab first.")
            else:
                # 1. Script Selection
                script_map = {
                    f"Script #{s.get('id')}: {s.get('title')} ({s.get('duration_target_sec')}s • {s.get('word_count')}w)": s.get("id")
                    for s in approved_scripts
                }
                selected_script_label = st.selectbox("Select Approved Script for Narration", options=list(script_map.keys()), index=0)
                selected_script_id = script_map[selected_script_label]
                selected_script = next((s for s in approved_scripts if s.get("id") == selected_script_id), None)

                # Show Script Hook and Target
                if selected_script:
                    st.markdown(
                        f"""
                        <div style="background: rgba(0, 255, 135, 0.05); border-left: 3px solid #00FF87; padding: 8px 12px; margin-bottom: 12px; border-radius: 4px;">
                            <span style="color: #00FF87; font-weight: 700; font-size: 0.8rem;">🎯 TARGET HOOK:</span>
                            <span style="color: #F8FAFC; font-size: 0.95rem; margin-left: 6px;">"{selected_script.get('hook')}"</span>
                            <span style="color: #94A3B8; font-size: 0.8rem; margin-left: 10px;">(Target: {selected_script.get('duration_target_sec')}s • Words: {selected_script.get('word_count')})</span>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )

                # 2. Narration Method Choice
                narration_mode = st.radio(
                    "Select Narration Method",
                    options=[
                        "🤖 AI-Generated Voice (Edge-TTS Neural / Windows SAPI5)",
                        "🎙️ Record My Own Voice (Microphone)",
                        "📁 Upload My Own Recording (WAV, MP3, M4A)"
                    ],
                    index=0,
                    horizontal=True
                )

                st.markdown("<hr style='margin: 15px 0; border-color: #1E293B;'>", unsafe_allow_html=True)

                # -------------------------------------------------------------
                # MODE 1: AI-Generated Voice
                # -------------------------------------------------------------
                if "AI-Generated Voice" in narration_mode:
                    v_col1, v_col2 = st.columns([3, 2])

                    with v_col1:
                        voice_names = {
                            f"{v.get('display_name')} ({v.get('gender')} • {v.get('accent')})": v.get("voice_id")
                            for v in available_voices
                        } if available_voices else {"Christopher (US Sports)": "en-US-ChristopherNeural"}
                        selected_voice_label = st.selectbox("Choose AI Voice Persona", options=list(voice_names.keys()), index=0)
                        chosen_voice_id = voice_names[selected_voice_label]

                    with v_col2:
                        speed_slider = st.slider("Speaking Pace / Speed", min_value=0.8, max_value=1.3, value=1.0, step=0.05, format="%.2fx")

                    use_segments = st.checkbox("Segment Synchronization (Synchronizes timing per scene)", value=True)

                    with st.expander("📖 Football Pronunciation Dictionary Preview"):
                        st.caption("Ensures non-English football names and abbreviations are articulated accurately by the TTS model.")
                        pron_dict_res = fetch_api("voice/pronunciations")
                        prons = pron_dict_res.get("data", {}) if pron_dict_res.get("success") else {}
                        p_items = list(prons.items())[:8]
                        p_cols = st.columns(2)
                        for idx, (term, phon) in enumerate(p_items):
                            col_idx = idx % 2
                            with p_cols[col_idx]:
                                st.markdown(f"• **{term}** ➔ `{phon}`")

                    if st.button("✨ Synthesize AI Narration", type="primary", use_container_width=True):
                        with st.spinner("Synthesizing neural voice narration, normalizing loudness, and building segment markers..."):
                            payload = {
                                "script_id": selected_script_id,
                                "voice_id": chosen_voice_id,
                                "speaking_speed": speed_slider,
                                "voice_engine": "edge-tts",
                                "segment_mode": use_segments
                            }
                            synth_res = fetch_api("voice/generate-ai", method="POST", payload=payload)
                            if synth_res.get("success"):
                                st.success(f"✅ Voice narration generated successfully ({synth_res['data']['duration_sec']}s audio)!")
                                st.rerun()
                            else:
                                st.error(f"Synthesis failed: {synth_res.get('error')}")

                # -------------------------------------------------------------
                # MODE 2: Record My Own Voice (Microphone)
                # -------------------------------------------------------------
                elif "Record My Own Voice" in narration_mode:
                    st.markdown("#### 🎙️ Live In-Browser Voice Recording")
                    st.caption("Read the script transcript below into your microphone. Your original recording is preserved with zero loss, then standardized to broadcast standards via FFmpeg.")

                    # Show teleprompter text
                    if selected_script:
                        with st.expander("📜 Teleprompter: Full Script Narration to Read", expanded=True):
                            st.markdown(
                                f"""
                                <div style="font-size: 1.1rem; line-height: 1.6; color: #F8FAFC; background: #0F172A; padding: 15px; border-radius: 6px; border: 1px solid #334155;">
                                {selected_script.get('full_narration')}
                                </div>
                                """,
                                unsafe_allow_html=True
                            )

                    # Streamlit native audio input (Microphone capture)
                    audio_val = st.audio_input("Click record to capture your vocal narration:")

                    if audio_val is not None:
                        st.audio(audio_val, format="audio/wav")
                        st.caption(f"Audio recorded: **{audio_val.name}** ({round(audio_val.size / 1024, 1)} KB)")

                        if st.button("💾 Save & Process Microphone Recording", type="primary", use_container_width=True):
                            with st.spinner("Processing recording, normalizing loudness (-16 LUFS), and aligning script segments..."):
                                raw_bytes = audio_val.read()
                                b64_payload = base64.b64encode(raw_bytes).decode("utf-8")
                                rec_payload = {
                                    "script_id": selected_script_id,
                                    "audio_base64": b64_payload,
                                    "format": "wav",
                                    "voice_label": "Creator Microphone Recording"
                                }
                                rec_res = fetch_api("voice/record", method="POST", payload=rec_payload)
                                if rec_res.get("success"):
                                    st.success(f"✅ Personal recording saved and normalized ({rec_res['data']['duration_sec']}s)!")
                                    st.rerun()
                                else:
                                    st.error(f"Failed to process recording: {rec_res.get('error')}")

                # -------------------------------------------------------------
                # MODE 3: Upload My Own Recording
                # -------------------------------------------------------------
                elif "Upload My Own Recording" in narration_mode:
                    st.markdown("#### 📁 Upload Audio File")
                    st.caption("Upload a pre-recorded voice track (WAV, MP3, M4A, OGG). The original file is preserved, and a normalized copy is created for video rendering.")

                    uploaded_file = st.file_uploader(
                        "Choose an audio file",
                        type=["wav", "mp3", "m4a", "aac", "ogg"],
                        help="Maximum file size: 25MB"
                    )

                    if uploaded_file is not None:
                        st.audio(uploaded_file)
                        st.caption(f"File: **{uploaded_file.name}** • Size: `{round(uploaded_file.size / (1024 * 1024), 2)} MB`")

                        if st.button("💾 Save & Normalize Uploaded Recording", type="primary", use_container_width=True):
                            with st.spinner("Uploading file, preserving original recording, and executing FFmpeg normalization..."):
                                file_bytes = uploaded_file.read()
                                upload_res = upload_file_api(
                                    endpoint="voice/upload",
                                    file_bytes=file_bytes,
                                    filename=uploaded_file.name,
                                    form_data={"script_id": str(selected_script_id)}
                                )
                                if upload_res.get("success"):
                                    st.success(f"✅ Upload processed and normalized ({upload_res['data']['duration_sec']}s)!")
                                    st.rerun()
                                else:
                                    st.error(f"Upload failed: {upload_res.get('error')}")

            st.markdown("</div>", unsafe_allow_html=True)

        # -------------------------------------------------------------
        # Section B: Audio Asset Library & Scene Synchronization
        # -------------------------------------------------------------
        st.markdown("### 🎚️ Master Narration Library & Scene Alignment")

        if not audio_assets:
            st.info("No audio narration assets have been created yet. Generate AI speech or record your voice above.")
        else:
            # Filter assets
            af_col1, af_col2 = st.columns(2)
            with af_col1:
                method_filter = st.selectbox("Filter by Narration Method", ["All", "AI Generated", "Personal Recording", "Upload"], index=0)
            with af_col2:
                status_filter = st.selectbox("Filter by Audio Status", ["All", "Pending", "Approved", "Rejected"], index=0)

            filtered_assets = audio_assets
            if method_filter == "AI Generated":
                filtered_assets = [a for a in filtered_assets if a.get("narration_method") == "ai_generated"]
            elif method_filter == "Personal Recording":
                filtered_assets = [a for a in filtered_assets if a.get("narration_method") == "own_voice_recording"]
            elif method_filter == "Upload":
                filtered_assets = [a for a in filtered_assets if a.get("narration_method") == "own_voice_upload"]

            if status_filter != "All":
                filtered_assets = [a for a in filtered_assets if a.get("approval_status") == status_filter.lower()]

            st.caption(f"Showing **{len(filtered_assets)}** audio tracks")

            for asset in filtered_assets:
                a_id = asset.get("id")
                method = asset.get("narration_method", "ai_generated")
                dur = asset.get("duration_sec", 0.0)
                app_status = asset.get("approval_status", "pending").upper()
                engine = asset.get("voice_engine", "tts")
                voice_label = asset.get("voice_id", "default")
                proc_status = asset.get("processing_status", "processed")

                status_color = "#00FF87" if app_status == "APPROVED" else ("#FF4D4D" if app_status == "REJECTED" else "#FFB703")
                method_badge = "🤖 AI Speech" if method == "ai_generated" else ("🎙️ Mic Recording" if method == "own_voice_recording" else "📁 Audio Upload")

                with st.expander(f"🎵 Audio #{a_id} • {method_badge} ({dur}s) — [{app_status}]", expanded=False):
                    ab1, ab2, ab3, ab4 = st.columns([2, 1, 1, 2])
                    with ab1:
                        st.markdown(
                            f"<span style='background: rgba({ '0,255,135' if app_status == 'APPROVED' else ('255,77,77' if app_status == 'REJECTED' else '255,183,3') }, 0.15); "
                            f"color: {status_color}; border: 1px solid {status_color}; padding: 3px 8px; border-radius: 4px; font-weight: 700; font-size: 0.8rem;'>"
                            f"● {app_status}</span> "
                            f"<span style='background: #1E293B; color: #94A3B8; padding: 3px 8px; border-radius: 4px; font-size: 0.8rem;'>"
                            f"{method_badge} • {dur}s</span>",
                            unsafe_allow_html=True
                        )
                    with ab2:
                        st.markdown(f"**Format:** `{asset.get('format', 'mp3').upper()}`")
                    with ab3:
                        st.markdown(f"**Sample Rate:** `{asset.get('sample_rate', 44100)} Hz`")
                    with ab4:
                        st.markdown(f"**Engine/Voice:** `{engine} ({voice_label})`")

                    st.markdown("<hr style='margin: 10px 0; border-color: #1E293B;'>", unsafe_allow_html=True)

                    # Stream Audio Player
                    stream_url = f"{BACKEND_API_BASE}/voice/stream/{a_id}"
                    st.audio(stream_url)

                    # Sub-tabs for Segments, Diagnostics, and File Info
                    t_segs, t_diag, t_meta = st.tabs(["⏱️ Synchronized Scene Segments", "🔍 Audio Quality Diagnostics", "📁 File Information"])

                    with t_segs:
                        segments = asset.get("segments", [])
                        if segments:
                            st.caption("Scene-level start and end timestamps matching Phase 4 script segments for video render engine.")
                            for seg in segments:
                                s_idx = seg.get("segment_idx", 1)
                                s_name = seg.get("segment_name", f"Scene {s_idx}").replace("_", " ").title()
                                s_start = seg.get("start_time_sec", 0.0)
                                s_end = seg.get("end_time_sec", 0.0)
                                s_dur = seg.get("duration_sec", 0.0)
                                s_text = seg.get("narration_text", "")

                                st.markdown(
                                    f"""
                                    <div style="background: #111827; border: 1px solid #1E293B; border-radius: 6px; padding: 8px 12px; margin-bottom: 8px;">
                                        <div style="display: flex; justify-content: space-between;">
                                            <span style="color: #00FF87; font-weight: 700; font-size: 0.85rem;">SCENE {s_idx}: {s_name}</span>
                                            <span style="color: #38BDF8; font-size: 0.8rem; font-family: monospace;">[{s_start:.2f}s ➔ {s_end:.2f}s] ({s_dur:.2f}s)</span>
                                        </div>
                                        <div style="color: #E2E8F0; font-size: 0.85rem; margin-top: 4px;">"{s_text}"</div>
                                    </div>
                                    """,
                                    unsafe_allow_html=True
                                )
                        else:
                            st.caption("Full track narration without segmented breakdown.")

                    with t_diag:
                        val = asset.get("validation_results", {})
                        if val:
                            passed = val.get("passed", True)
                            st.markdown(f"**Integrity Status:** {'✅ Passed Broadcast Quality Standards' if passed else '⚠️ Validation Notices'}")
                            checks = val.get("checks", {})
                            st.markdown(f"- Format Supported: {'✅' if checks.get('supported_format') else '❌'}")
                            st.markdown(f"- File Non-Empty: {'✅' if checks.get('non_empty') else '❌'}")
                            st.markdown(f"- Duration Bounds: {'✅' if checks.get('duration_reasonable') else '⚠️'}")
                            st.markdown(f"- Script Duration Tolerance: {'✅' if checks.get('script_duration_tolerance') else '⚠️'}")
                            st.markdown(f"- Silence Check: {'✅' if checks.get('excessive_silence') else '⚠️'}")
                            st.markdown(f"- No Clipping: {'✅' if checks.get('no_clipping') else '⚠️'}")

                            for w in val.get("warnings", []):
                                st.warning(f"⚠️ {w}")
                        else:
                            st.caption("No validation data recorded.")

                    with t_meta:
                        st.markdown(f"- **Processed File Path:** `{asset.get('file_path')}`")
                        if asset.get("original_file_path"):
                            st.markdown(f"- **Original File Path (Preserved):** `{asset.get('original_file_path')}`")
                        st.markdown(f"- **File Size:** `{round(asset.get('file_size_bytes', 0) / 1024, 1)} KB`")
                        st.markdown(f"- **Script ID:** `#{asset.get('script_id')}`")

                    # Action buttons
                    st.markdown("<hr style='margin: 12px 0; border-color: #1E293B;'>", unsafe_allow_html=True)
                    act_c1, act_c2, act_c3, act_c4 = st.columns([1, 1, 1, 1])

                    with act_c1:
                        if app_status != "APPROVED":
                            if st.button("✅ Approve Audio", key=f"app_aud_{a_id}", use_container_width=True):
                                res = fetch_api(f"voice/assets/{a_id}/status", method="PATCH", payload={"approval_status": "approved"})
                                if res.get("success"):
                                    st.success("Audio track approved!")
                                    st.rerun()

                    with act_c2:
                        if app_status != "REJECTED":
                            if st.button("❌ Reject Audio", key=f"rej_aud_{a_id}", use_container_width=True):
                                res = fetch_api(f"voice/assets/{a_id}/status", method="PATCH", payload={"approval_status": "rejected"})
                                if res.get("success"):
                                    st.warning("Audio track rejected.")
                                    st.rerun()

                    with act_c3:
                        if app_status != "APPROVED":
                            if st.button("🗑️ Delete Audio", key=f"del_aud_{a_id}", use_container_width=True):
                                res = fetch_api(f"voice/assets/{a_id}", method="DELETE")
                                if res.get("success"):
                                    st.info("Audio asset deleted.")
                                    st.rerun()
                                else:
                                    st.error(f"Delete failed: {res.get('error')}")

                    with act_c4:
                        if method == "ai_generated":
                            if st.button("🔄 Regenerate AI", key=f"regen_aud_{a_id}", use_container_width=True):
                                with st.spinner("Regenerating AI narration..."):
                                    res = fetch_api(f"voice/assets/{a_id}/regenerate", method="POST")
                                    if res.get("success"):
                                        st.success("Regenerated new narration track!")
                                        st.rerun()
                                    else:
                                        st.error(f"Regeneration failed: {res.get('error')}")
