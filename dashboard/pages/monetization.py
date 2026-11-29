"""
FootyFlow AI - Monetization Guardian Dashboard (Phase 7 – Stage 5)
Interactive control room for automated monetization risk screening, multi-platform findings,
asynchronous worker queue telemetry, and human editorial review.
"""

from datetime import datetime
from typing import Dict, Any, List, Optional
import streamlit as st

from dashboard.components import render_page_header, render_kpi_card, fetch_api


# --------------------------------------------------------------------------
# Badge Helpers
# --------------------------------------------------------------------------

def get_risk_badge(risk: Optional[str]) -> str:
    """Returns styled HTML badge for overall risk status."""
    r = str(risk or "unknown").lower().strip()
    badges = {
        "low_risk": ("#10B981", "rgba(16, 185, 129, 0.15)", "LOW RISK"),
        "clear": ("#10B981", "rgba(16, 185, 129, 0.15)", "LOW RISK"),
        "needs_review": ("#F59E0B", "rgba(245, 158, 11, 0.15)", "NEEDS REVIEW"),
        "high_risk": ("#F97316", "rgba(249, 115, 22, 0.15)", "HIGH RISK"),
        "flagged": ("#F97316", "rgba(249, 115, 22, 0.15)", "HIGH RISK"),
        "blocked": ("#EF4444", "rgba(239, 68, 68, 0.15)", "BLOCKED"),
        "incomplete": ("#94A3B8", "rgba(148, 163, 184, 0.15)", "INCOMPLETE"),
        "unknown": ("#94A3B8", "rgba(148, 163, 184, 0.15)", "UNKNOWN"),
    }
    color, bg, label = badges.get(r, ("#94A3B8", "rgba(148, 163, 184, 0.15)", r.upper()))
    return (
        f'<span style="background:{bg}; color:{color}; border:1px solid {color}66; '
        f'padding:3px 10px; border-radius:6px; font-size:0.75rem; font-weight:700; '
        f'letter-spacing:0.5px;">● {label}</span>'
    )


def get_review_badge(status: Optional[str]) -> str:
    """Returns styled HTML badge for human editorial review status."""
    s = str(status or "pending").lower().strip()
    badges = {
        "pending": ("#38BDF8", "rgba(56, 189, 248, 0.15)", "PENDING REVIEW"),
        "approved": ("#10B981", "rgba(16, 185, 129, 0.15)", "APPROVED"),
        "rejected": ("#EF4444", "rgba(239, 68, 68, 0.15)", "REJECTED"),
        "overridden": ("#A855F7", "rgba(168, 85, 247, 0.15)", "OVERRIDDEN"),
    }
    color, bg, label = badges.get(s, ("#94A3B8", "rgba(148, 163, 184, 0.15)", s.upper()))
    return (
        f'<span style="background:{bg}; color:{color}; border:1px solid {color}66; '
        f'padding:3px 10px; border-radius:6px; font-size:0.75rem; font-weight:700; '
        f'letter-spacing:0.5px;">{label}</span>'
    )


def get_execution_badge(exec_status: Optional[str]) -> str:
    """Returns styled HTML badge for execution lifecycle status."""
    e = str(exec_status or "queued").lower().strip()
    badges = {
        "queued": ("#F59E0B", "rgba(245, 158, 11, 0.15)", "QUEUED"),
        "running": ("#38BDF8", "rgba(56, 189, 248, 0.15)", "RUNNING"),
        "completed": ("#10B981", "rgba(16, 185, 129, 0.15)", "COMPLETED"),
        "failed": ("#EF4444", "rgba(239, 68, 68, 0.15)", "FAILED"),
        "incomplete": ("#94A3B8", "rgba(148, 163, 184, 0.15)", "INCOMPLETE"),
    }
    color, bg, label = badges.get(e, ("#94A3B8", "rgba(148, 163, 184, 0.15)", e.upper()))
    return (
        f'<span style="background:{bg}; color:{color}; border:1px solid {color}66; '
        f'padding:2px 8px; border-radius:4px; font-size:0.72rem; font-weight:600;">{label}</span>'
    )


def get_severity_badge(severity: Optional[str]) -> str:
    """Returns styled HTML badge for finding severity."""
    sev = str(severity or "info").lower().strip()
    badges = {
        "critical": ("#EF4444", "rgba(239, 68, 68, 0.2)", "CRITICAL"),
        "high": ("#F97316", "rgba(249, 115, 22, 0.2)", "HIGH"),
        "medium": ("#F59E0B", "rgba(245, 158, 11, 0.15)", "MEDIUM"),
        "low": ("#38BDF8", "rgba(56, 189, 248, 0.15)", "LOW"),
        "info": ("#64748B", "rgba(100, 116, 139, 0.15)", "INFO"),
    }
    color, bg, label = badges.get(sev, ("#94A3B8", "rgba(148, 163, 184, 0.15)", sev.upper()))
    return (
        f'<span style="background:{bg}; color:{color}; border:1px solid {color}66; '
        f'padding:2px 7px; border-radius:4px; font-size:0.72rem; font-weight:700;">{label}</span>'
    )


# --------------------------------------------------------------------------
# Main Page Render Function
# --------------------------------------------------------------------------

def render_monetization_page():
    render_page_header(
        title="Monetization Guardian",
        subtitle="Automated multi-platform copyright, fair use, and monetization policy verification.",
        badge="Phase 7: Operational",
    )

    # Manage active inspection selection in session state
    if "selected_assessment_id" not in st.session_state:
        st.session_state["selected_assessment_id"] = None

    # ----------------------------------------------------------------------
    # 1. Fetch Overview & Telemetry Data
    # ----------------------------------------------------------------------
    assessments_res = fetch_api("monetization/assessments?limit=200")
    queue_res = fetch_api("monetization/queue/status")

    if assessments_res.get("is_offline"):
        st.error(assessments_res["error"])
        return

    all_assessments: List[Dict[str, Any]] = assessments_res.get("data", []) if assessments_res.get("success") else []
    queue_data: Dict[str, Any] = queue_res.get("data", {}) if queue_res.get("success") else {}

    # Compute high-level metrics
    total_assessments = len(all_assessments)
    completed_count = sum(1 for a in all_assessments if a.get("execution_status") == "completed")
    in_flight_count = sum(1 for a in all_assessments if a.get("execution_status") in ["queued", "running"])
    failed_count = sum(1 for a in all_assessments if a.get("execution_status") in ["failed", "incomplete"])

    # Risk distribution
    risk_counts = {
        "low_risk": sum(1 for a in all_assessments if a.get("overall_risk") in ["low_risk", "clear"]),
        "needs_review": sum(1 for a in all_assessments if a.get("overall_risk") == "needs_review"),
        "high_risk": sum(1 for a in all_assessments if a.get("overall_risk") in ["high_risk", "flagged"]),
        "blocked": sum(1 for a in all_assessments if a.get("overall_risk") == "blocked"),
        "incomplete": sum(1 for a in all_assessments if a.get("overall_risk") in ["incomplete", "unknown"]),
    }

    # Review distribution
    review_counts = {
        "pending": sum(1 for a in all_assessments if a.get("review_status") == "pending"),
        "approved": sum(1 for a in all_assessments if a.get("review_status") == "approved"),
        "rejected": sum(1 for a in all_assessments if a.get("review_status") == "rejected"),
        "overridden": sum(1 for a in all_assessments if a.get("review_status") == "overridden"),
    }

    # ----------------------------------------------------------------------
    # Section A: Overview KPIs
    # ----------------------------------------------------------------------
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("Total Assessments", str(total_assessments), subtitle="All Runs", delta="● Historical")
    with c2:
        render_kpi_card("Completed Audits", str(completed_count), subtitle="Analyzed", delta="● Scored")
    with c3:
        delta_in_flight = "▲ Processing" if in_flight_count > 0 else "● Idle"
        render_kpi_card("Queue / In-Flight", str(in_flight_count), subtitle="Active Jobs", delta=delta_in_flight)
    with c4:
        delta_failed = "⚠️ Needs Action" if failed_count > 0 else "● 0 Failures"
        render_kpi_card("Failed / Incomplete", str(failed_count), subtitle="Interrupted", delta=delta_failed)

    # Risk & Review Distribution Pill Bars
    st.markdown(
        f"""
        <div class="ff-card" style="margin-top: 10px; padding: 12px 18px;">
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
                <div>
                    <span style="color:#94A3B8; font-size:0.8rem; font-weight:700; text-transform:uppercase; margin-right:12px;">Risk Distribution:</span>
                    <span style="color:#10B981; font-weight:700; margin-right:10px;">● Low: {risk_counts['low_risk']}</span>
                    <span style="color:#F59E0B; font-weight:700; margin-right:10px;">● Needs Review: {risk_counts['needs_review']}</span>
                    <span style="color:#F97316; font-weight:700; margin-right:10px;">● High: {risk_counts['high_risk']}</span>
                    <span style="color:#EF4444; font-weight:700; margin-right:10px;">● Blocked: {risk_counts['blocked']}</span>
                    <span style="color:#94A3B8; font-weight:700;">● Incomplete: {risk_counts['incomplete']}</span>
                </div>
                <div>
                    <span style="color:#94A3B8; font-size:0.8rem; font-weight:700; text-transform:uppercase; margin-right:12px;">Human Review:</span>
                    <span style="color:#38BDF8; font-weight:700; margin-right:10px;">Pending: {review_counts['pending']}</span>
                    <span style="color:#10B981; font-weight:700; margin-right:10px;">Approved: {review_counts['approved']}</span>
                    <span style="color:#EF4444; font-weight:700; margin-right:10px;">Rejected: {review_counts['rejected']}</span>
                    <span style="color:#A855F7; font-weight:700;">Overridden: {review_counts['overridden']}</span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.write("")

    # ----------------------------------------------------------------------
    # Section F: Worker Queue Telemetry
    # ----------------------------------------------------------------------
    with st.expander("⚡ Worker Queue Telemetry & Concurrency Monitor", expanded=False):
        q_cols = st.columns(4)
        worker_cap = queue_data.get("worker_capacity", 2)
        active_jobs = queue_data.get("active_jobs", 0)
        q_len = queue_data.get("queue_length", 0)
        max_q = queue_data.get("max_queue_size", 10)
        last_run = queue_data.get("last_run", "No activity recorded")

        with q_cols[0]:
            st.metric("Worker Concurrency", f"{worker_cap} threads")
        with q_cols[1]:
            st.metric("Active Workers", f"{active_jobs} / {worker_cap}")
        with q_cols[2]:
            st.metric("Pending Queue", f"{q_len} / {max_q} max")
        with q_cols[3]:
            st.metric("Last Activity", str(last_run)[:19] if last_run else "None")

        if st.button("🔄 Refresh Telemetry", key="refresh_queue_telemetry"):
            st.rerun()

    # ----------------------------------------------------------------------
    # Main Dashboard Tabs
    # ----------------------------------------------------------------------
    tabs = st.tabs([
        "🚀 New Assessment",
        "📋 Assessment History",
        "🔍 Assessment Details & Review",
    ])

    # ----------------------------------------------------------------------
    # Section B: New Assessment Tab
    # ----------------------------------------------------------------------
    with tabs[0]:
        st.subheader("🚀 Run Monetization Screening")
        st.markdown(
            "Select an existing vertical video project to enqueue an asynchronous multi-platform "
            "compliance audit across **YouTube Shorts**, **Instagram Reels**, and **TikTok**."
        )

        projects_res = fetch_api("video/projects?limit=100")
        projects_data: List[Dict[str, Any]] = projects_res.get("data", []) if projects_res.get("success") else []

        if not projects_data:
            st.info("ℹ️ No video projects found. Generate a video project in **Video Production** first.")
        else:
            project_options = {
                p["id"]: f"#{p['id']} — {p.get('title', 'Untitled')} ({p.get('status', 'draft')})"
                for p in projects_data
            }

            selected_proj_id = st.selectbox(
                "Select Video Project to Audit",
                options=list(project_options.keys()),
                format_func=lambda pid: project_options[pid],
                key="new_assessment_project_select",
            )

            # Display selected project readiness
            selected_proj = next((p for p in projects_data if p["id"] == selected_proj_id), None)
            if selected_proj:
                st.markdown(
                    f"""
                    <div class="ff-card">
                        <div style="display:flex; justify-content:space-between; align-items:center;">
                            <strong style="color:#00FF87; font-size:1.05rem;">{selected_proj.get('title')}</strong>
                            <span class="badge-ready">{selected_proj.get('status', 'draft').upper()}</span>
                        </div>
                        <div style="color:#94A3B8; font-size:0.85rem; margin-top:8px; line-height:1.6;">
                            <strong>Project ID:</strong> #{selected_proj['id']} &nbsp;|&nbsp;
                            <strong>Script ID:</strong> #{selected_proj.get('script_id', 'None')} &nbsp;|&nbsp;
                            <strong>Audio ID:</strong> #{selected_proj.get('audio_asset_id', 'None')} &nbsp;|&nbsp;
                            <strong>Duration:</strong> {selected_proj.get('target_duration_sec', 45)}s &nbsp;|&nbsp;
                            <strong>Aspect Ratio:</strong> {selected_proj.get('aspect_ratio', '9:16')}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                # Safe Enqueue Button (Non-blocking)
                if st.button("🛡️ Enqueue Monetization Assessment", key="btn_enqueue_assessment"):
                    with st.spinner("Submitting to background worker queue..."):
                        enqueue_res = fetch_api(
                            "monetization/assessments",
                            method="POST",
                            payload={"video_project_id": selected_proj_id},
                        )

                        if enqueue_res.get("success"):
                            new_aid = enqueue_res["data"]["id"]
                            st.success(
                                f"✅ Assessment #{new_aid} enqueued successfully! "
                                f"Background workers are analyzing copyright, originality, and policy rules."
                            )
                            st.session_state["selected_assessment_id"] = new_aid
                            st.rerun()
                        else:
                            status_code = enqueue_res.get("status_code", 500)
                            err_msg = enqueue_res.get("error", "Unknown error")
                            if status_code == 429:
                                st.error(f"⏳ **Queue Full (429)**: {err_msg}")
                            elif status_code == 503:
                                st.error(f"⚠️ **Service Unavailable (503)**: {err_msg}")
                            elif status_code == 404:
                                st.error(f"❌ **Not Found (404)**: {err_msg}")
                            else:
                                st.error(f"❌ **Enqueue Failed**: {err_msg}")

    # ----------------------------------------------------------------------
    # Section C: Assessment History Tab
    # ----------------------------------------------------------------------
    with tabs[1]:
        st.subheader("📋 Monetization Assessment History")

        # Filters Bar
        f1, f2, f3, f4 = st.columns([2, 2, 2, 1])
        with f1:
            exec_filter = st.selectbox(
                "Execution Status",
                options=["All", "queued", "running", "completed", "failed", "incomplete"],
                key="filter_exec_status",
            )
        with f2:
            risk_filter = st.selectbox(
                "Overall Risk",
                options=["All", "low_risk", "needs_review", "high_risk", "blocked", "incomplete"],
                key="filter_risk_status",
            )
        with f3:
            review_filter = st.selectbox(
                "Human Review",
                options=["All", "pending", "approved", "rejected", "overridden"],
                key="filter_review_status",
            )
        with f4:
            st.write("")
            st.write("")
            if st.button("🔄 Refresh", key="btn_refresh_history"):
                st.rerun()

        # Build query params
        params: Dict[str, Any] = {"limit": 100}
        if exec_filter != "All":
            params["execution_status"] = exec_filter
        if risk_filter != "All":
            params["overall_risk"] = risk_filter
        if review_filter != "All":
            params["review_status"] = review_filter

        filtered_res = fetch_api("monetization/assessments", params=params)
        filtered_assessments: List[Dict[str, Any]] = (
            filtered_res.get("data", []) if filtered_res.get("success") else []
        )

        if not filtered_assessments:
            st.info("ℹ️ No monetization assessments match the selected filter criteria.")
        else:
            for item in filtered_assessments:
                aid = item["id"]
                pid = item.get("video_project_id")
                created = str(item.get("created_at") or "")[:19]
                score = item.get("risk_score", 0)
                risk_badge = get_risk_badge(item.get("overall_risk"))
                exec_badge = get_execution_badge(item.get("execution_status"))
                rev_badge = get_review_badge(item.get("review_status"))

                cols = st.columns([1, 2, 2, 1.5, 1.5, 1.5, 1])
                with cols[0]:
                    st.markdown(f"**#{aid}**")
                with cols[1]:
                    st.markdown(f"Project **#{pid}**")
                with cols[2]:
                    st.caption(created)
                with cols[3]:
                    st.markdown(f"Score: **{score}%** &nbsp;{risk_badge}", unsafe_allow_html=True)
                with cols[4]:
                    st.markdown(exec_badge, unsafe_allow_html=True)
                with cols[5]:
                    st.markdown(rev_badge, unsafe_allow_html=True)
                with cols[6]:
                    if st.button("Inspect", key=f"inspect_btn_{aid}"):
                        st.session_state["selected_assessment_id"] = aid
                        st.rerun()

                st.divider()

    # ----------------------------------------------------------------------
    # Section D & E: Assessment Details & Human Review Tab
    # ----------------------------------------------------------------------
    with tabs[2]:
        active_aid = st.session_state.get("selected_assessment_id")

        if not active_aid and all_assessments:
            # Default to newest assessment
            active_aid = all_assessments[0]["id"]
            st.session_state["selected_assessment_id"] = active_aid

        if not active_aid:
            st.info("ℹ️ No assessment selected. Enqueue or choose an assessment from the History tab.")
        else:
            # Fetch full assessment details
            detail_res = fetch_api(f"monetization/assessments/{active_aid}")
            if not detail_res.get("success"):
                st.error(f"❌ Failed to load assessment #{active_aid}: {detail_res.get('error')}")
            else:
                detail: Dict[str, Any] = detail_res["data"]

                # Quick assessment selector dropdown
                sel_col1, sel_col2 = st.columns([3, 1])
                with sel_col1:
                    st.markdown(f"### 🔍 Assessment Inspection: #{detail['id']}")
                with sel_col2:
                    assessment_choices = {a["id"]: f"#{a['id']} (Proj #{a['video_project_id']})" for a in all_assessments}
                    if assessment_choices:
                        new_choice = st.selectbox(
                            "Switch Assessment",
                            options=list(assessment_choices.keys()),
                            index=list(assessment_choices.keys()).index(active_aid) if active_aid in assessment_choices else 0,
                            format_func=lambda x: assessment_choices[x],
                            key="quick_assessment_switcher",
                            label_visibility="collapsed",
                        )
                        if new_choice != active_aid:
                            st.session_state["selected_assessment_id"] = new_choice
                            st.rerun()

                # Top Assessment Overview Banner
                risk_badge = get_risk_badge(detail.get("overall_risk"))
                exec_badge = get_execution_badge(detail.get("execution_status"))
                rev_badge = get_review_badge(detail.get("review_status"))
                risk_score = detail.get("risk_score", 0)

                st.markdown(
                    f"""
                    <div class="ff-card">
                        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
                            <div>
                                <span style="color:#94A3B8; font-size:0.85rem; font-weight:700;">VIDEO PROJECT:</span>
                                <strong style="color:#FFFFFF; font-size:1.1rem; margin-left:8px;">#{detail.get('video_project_id')}</strong>
                                <span style="margin: 0 12px; color:#475569;">|</span>
                                <span style="color:#94A3B8; font-size:0.85rem; font-weight:700;">AGGREGATE RISK SCORE:</span>
                                <strong style="color:#00FF87; font-size:1.1rem; margin-left:8px;">{risk_score}%</strong>
                            </div>
                            <div style="display:flex; align-items:center; gap:8px;">
                                {risk_badge}
                                {exec_badge}
                                {rev_badge}
                            </div>
                        </div>
                        <div style="color:#64748B; font-size:0.8rem; margin-top:10px;">
                            Created: <code>{str(detail.get('created_at'))[:19]}</code> &nbsp;|&nbsp;
                            Updated: <code>{str(detail.get('updated_at'))[:19]}</code>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                # Interruption Notice (if interrupted finding exists)
                if detail.get("interruption_finding"):
                    int_f = detail["interruption_finding"]
                    st.error(
                        f"⚠️ **Assessment Interruption Recorded**: Reason: `{int_f.get('reason')}`\n\n"
                        f"{int_f.get('details')}"
                    )

                # Platform Assessments & Grouped Findings
                st.markdown("#### 📱 Platform Assessment Breakdown")
                plat_tabs = st.tabs(["🔴 YouTube Shorts", "📸 Instagram Reels", "🎵 TikTok"])

                platform_assessments: List[Dict[str, Any]] = detail.get("platform_assessments", [])
                plat_map = {pa["platform"].lower(): pa for pa in platform_assessments}

                platforms_list = [
                    ("youtube", plat_tabs[0]),
                    ("instagram", plat_tabs[1]),
                    ("tiktok", plat_tabs[2]),
                ]

                for p_key, tab in platforms_list:
                    with tab:
                        pa = plat_map.get(p_key)
                        if not pa:
                            st.caption(f"No {p_key.capitalize()} platform audit recorded.")
                        else:
                            st.markdown(
                                f"Platform Audit Status: {get_execution_badge(pa.get('execution_status'))}",
                                unsafe_allow_html=True,
                            )

                            findings: List[Dict[str, Any]] = pa.get("findings", [])
                            if not findings:
                                st.success(f"✅ Zero findings or policy markers flagged for {p_key.capitalize()}!")
                            else:
                                for f in findings:
                                    sev_badge = get_severity_badge(f.get("severity"))
                                    res_label = "✅ Resolved" if f.get("resolved") else "⚠️ Active"
                                    loc_text = f"📍 {f.get('location')}" if f.get("location") else ""

                                    # Build evidence links
                                    refs = []
                                    if f.get("visual_asset_id"):
                                        refs.append(f"VisualAsset #{f['visual_asset_id']}")
                                    if f.get("audio_asset_id"):
                                        refs.append(f"AudioAsset #{f['audio_asset_id']}")
                                    if f.get("script_id"):
                                        refs.append(f"Script #{f['script_id']}")
                                    if f.get("policy_source_id"):
                                        refs.append(f"PolicySource #{f['policy_source_id']}")
                                    ref_str = f"&nbsp;|&nbsp; <strong>Evidence:</strong> {', '.join(refs)}" if refs else ""

                                    st.markdown(
                                        f"""
                                        <div class="ff-card" style="padding:14px; margin-bottom:10px;">
                                            <div style="display:flex; justify-content:space-between; align-items:center;">
                                                <div>
                                                    {sev_badge} &nbsp;
                                                    <span style="color:#CBD5E1; font-weight:600;">{f.get('description')}</span>
                                                </div>
                                                <span style="color:#94A3B8; font-size:0.75rem;">{res_label}</span>
                                            </div>
                                            <div style="color:#64748B; font-size:0.8rem; margin-top:8px;">
                                                {loc_text} {ref_str}
                                            </div>
                                        </div>
                                        """,
                                        unsafe_allow_html=True,
                                    )

                st.divider()

                # ------------------------------------------------------------------
                # Section E: Human Editorial Review
                # ------------------------------------------------------------------
                st.markdown("### ✍️ Human Editorial Review")
                st.caption(
                    "Automated risk classification is strictly advisory. Channel publication requires "
                    "formal editorial approval. Automated findings and risk scores are immutable."
                )

                exec_status = detail.get("execution_status", "")
                if exec_status != "completed":
                    st.info(
                        f"🔒 **Review Locked**: Assessment #{detail['id']} is currently in `{exec_status}` status. "
                        "Assessments must reach `completed` status before human review decisions can be submitted."
                    )
                else:
                    rf1, rf2 = st.columns([1, 1])

                    with rf1:
                        st.markdown("##### Submit Review Decision")
                        with st.form(key=f"review_form_{detail['id']}"):
                            reviewer_name = st.text_input(
                                "Reviewer Name *",
                                value=st.session_state.get("reviewer_identity", ""),
                                placeholder="e.g. Lead Football Analyst",
                            )

                            current_rev = detail.get("review_status", "pending")
                            decision_options = ["approved", "rejected", "overridden"]
                            default_idx = (
                                decision_options.index(current_rev)
                                if current_rev in decision_options
                                else 0
                            )

                            review_decision = st.radio(
                                "Decision",
                                options=decision_options,
                                index=default_idx,
                                format_func=lambda d: f"{d.upper()} — {'Permits publishing' if d == 'approved' else 'Blocks publishing' if d == 'rejected' else 'Manual fair-use exception'}",
                            )

                            review_notes = st.text_area(
                                "Editorial Notes / Compliance Justification",
                                placeholder="Document reasons for approval, fair use defense, or rejection guidance...",
                            )

                            submit_btn = st.form_submit_button("Record Review Decision")

                            if submit_btn:
                                if not reviewer_name.strip():
                                    st.error("Reviewer name is required.")
                                elif review_decision == current_rev:
                                    st.warning(f"Assessment is already in '{current_rev}' status.")
                                else:
                                    st.session_state["reviewer_identity"] = reviewer_name.strip()
                                    review_payload = {
                                        "reviewer": reviewer_name.strip(),
                                        "status": review_decision,
                                        "notes": review_notes.strip() if review_notes else None,
                                    }
                                    review_res = fetch_api(
                                        f"monetization/assessments/{detail['id']}/review",
                                        method="PATCH",
                                        payload=review_payload,
                                    )

                                    if review_res.get("success"):
                                        st.success(f"✅ Review decision '{review_decision.upper()}' recorded successfully!")
                                        st.rerun()
                                    else:
                                        st.error(f"❌ Review submission failed: {review_res.get('error')}")

                    with rf2:
                        st.markdown("##### Historical Review Audit Trail")
                        reviews: List[Dict[str, Any]] = detail.get("reviews", [])
                        if not reviews:
                            st.caption("No human review decisions recorded yet.")
                        else:
                            for rev in reviews:
                                rev_badge_html = get_review_badge(rev.get("status"))
                                r_date = str(rev.get("created_at") or "")[:19]
                                r_notes = rev.get("notes") or "No notes provided."
                                st.markdown(
                                    f"""
                                    <div class="ff-card" style="padding:12px; margin-bottom:8px;">
                                        <div style="display:flex; justify-content:space-between; align-items:center;">
                                            <strong style="color:#F8FAFC;">{rev.get('reviewer')}</strong>
                                            {rev_badge_html}
                                        </div>
                                        <div style="color:#94A3B8; font-size:0.85rem; margin-top:6px;">
                                            {r_notes}
                                        </div>
                                        <div style="color:#64748B; font-size:0.75rem; margin-top:6px;">
                                            Timestamp: <code>{r_date}</code>
                                        </div>
                                    </div>
                                    """,
                                    unsafe_allow_html=True,
                                )
