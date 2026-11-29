"""
FootyFlow AI - Policy Intelligence Dashboard (Phase 2)
Interactive control room for official YouTube, Instagram, and TikTok policy monitoring,
change detection diff inspection, and actionable creator rule auditing.
"""
import streamlit as st
from datetime import datetime
from dashboard.components import render_page_header, render_kpi_card, fetch_api


def render_policy_page():
    render_page_header(
        title="Policy Intelligence Agent",
        subtitle="Monitors official YouTube, Meta, and TikTok policies to guide copyright-safe, monetizable content.",
        badge="Phase 2: Operational"
    )

    # 1. Fetch live policy status
    status_res = fetch_api("policy/status")
    status_data = status_res.get("data", {}) if status_res.get("success") else {}

    total_sources = status_data.get("total_sources", 0)
    total_snapshots = status_data.get("total_snapshots", 0)
    total_rules = status_data.get("total_rules", 0)
    unreviewed_changes = status_data.get("unreviewed_changes", 0)
    last_collection = status_data.get("last_successful_collection")
    is_outdated = status_data.get("is_outdated", False)
    warning_text = status_data.get("warning")

    # Render KPI Header Tiles
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("Monitored Sources", str(total_sources), subtitle="Official Pages", delta="● 10 URLs")
    with c2:
        render_kpi_card("Policy Snapshots", str(total_snapshots), subtitle="Historical Versions", delta="● Deduplicated")
    with c3:
        render_kpi_card("Creator Rules", str(total_rules), subtitle="Actionable Dos/Don'ts", delta="● Live Engine")
    with c4:
        delta_color = "▲ Review Required" if unreviewed_changes > 0 else "● Clear"
        render_kpi_card("Unreviewed Diffs", str(unreviewed_changes), subtitle="Pending Verification", delta=delta_color)

    # Outdated / Initial Collection Alert Banner
    if is_outdated and warning_text:
        st.warning(f"⚠️ **Policy Telemetry Notice**: {warning_text}")
    elif last_collection:
        st.caption(f"🕒 **Last Successful Official Collection**: `{last_collection}`")

    st.write("")

    # 2. Controls & Collection Bar
    with st.expander("⚡ Policy Crawl & Collection Trigger", expanded=False):
        st.markdown(
            """
            <p style="color:#94A3B8; font-size:0.85rem;">
                Triggering a collection will fetch official URLs from YouTube, Meta, and TikTok, extract clean content, 
                compute cryptographic SHA-256 hashes to prevent duplicate snapshots, detect added/removed text diffs, 
                and update creator rules.
            </p>
            """,
            unsafe_allow_html=True
        )
        col_plat, col_mode, col_btn = st.columns([2, 2, 2])
        with col_plat:
            crawl_platform = st.selectbox(
                "Platform Filter",
                ["All Platforms", "YouTube", "Instagram", "TikTok"],
                index=0
            )
        with col_mode:
            enable_ai_interp = st.checkbox("Extract Creator Rules via AI/Heuristics", value=True)
        with col_btn:
            st.write("")
            st.write("")
            if st.button("🚀 Run Policy Collection"):
                target_plat = None if crawl_platform == "All Platforms" else crawl_platform.lower()
                with st.spinner("Fetching official policy pages (polite crawler with retry safeguards)..."):
                    res = fetch_api(
                        "policy/collect",
                        method="POST",
                        payload={
                            "platform": target_plat,
                            "run_interpretation": enable_ai_interp
                        }
                    )
                    if res.get("success"):
                        data = res["data"]
                        st.success(
                            f"✅ Collection complete! Crawled: {data.get('sources_crawled', 0)} | "
                            f"New Snapshots: {data.get('new_snapshots', 0)} | "
                            f"Unchanged: {data.get('unchanged_snapshots', 0)} | "
                            f"Changes Detected: {data.get('changes_detected', 0)} | "
                            f"Rules: {data.get('rules_generated', 0)}"
                        )
                        st.rerun()
                    else:
                        st.error(f"Collection error: {res.get('error')}")

    st.write("")

    # 3. Main Multi-Tab Interface
    tab_rules, tab_changes, tab_sources, tab_history = st.tabs([
        "📋 Creator Rules & Guidance",
        "🚨 Policy Changes & Diffs",
        "🌐 Official Source Registry",
        "📜 Snapshot History"
    ])

    # ----------------------------------------------------
    # TAB 1: CREATOR RULES & GUIDANCE
    # ----------------------------------------------------
    with tab_rules:
        st.subheader("Actionable Platform Creator Rules")
        st.caption("Traceable rules extracted strictly from official platform policies to protect video monetization and reach.")

        # Filters
        f1, f2, f3, f4 = st.columns([2, 2, 2, 3])
        with f1:
            rule_plat = st.selectbox("Platform", ["All", "YouTube", "Instagram", "TikTok"], key="rf_plat")
        with f2:
            rule_cat = st.selectbox("Category", ["All", "monetization", "reused_content", "copyright_fair_use", "synthetic_ai", "creator_rewards", "community_guidelines"], key="rf_cat")
        with f3:
            rule_verif = st.selectbox("Verification", ["All", "unreviewed", "verified", "rejected"], key="rf_verif")
        with f4:
            rule_search = st.text_input("🔍 Search Rules", placeholder="e.g. reused, watermark, fair use...", key="rf_search")

        # Query API for rules
        plat_param = None if rule_plat == "All" else rule_plat.lower()
        cat_param = None if rule_cat == "All" else rule_cat.lower()
        verif_param = None if rule_verif == "All" else rule_verif.lower()
        search_param = rule_search.strip() if rule_search.strip() else None

        params = []
        if plat_param: params.append(f"platform={plat_param}")
        if cat_param: params.append(f"category={cat_param}")
        if verif_param: params.append(f"verification_status={verif_param}")
        if search_param: params.append(f"search={search_param}")
        endpoint = "policy/rules" + ("?" + "&".join(params) if params else "")

        rules_res = fetch_api(endpoint)
        rules_list = rules_res.get("data", []) if rules_res.get("success") else []

        if rules_list:
            for rule in rules_list:
                status_color = "#10B981" if rule.get("human_verification_status") == "verified" else "#F59E0B"
                st.markdown(
                    f"""
                    <div class="ff-card">
                        <div style="display:flex; justify-content:space-between; align-items:center;">
                            <div>
                                <span class="badge-platform">{rule.get('platform', '').upper()}</span>
                                <span class="ff-capability-pill">{rule.get('category', '').replace('_', ' ').title()}</span>
                                <span style="font-size:0.75rem; color:#94A3B8; margin-left:8px;">Confidence: {int(rule.get('confidence_level', 0.9)*100)}%</span>
                            </div>
                            <span style="color:{status_color}; font-size:0.8rem; font-weight:700; border:1px solid {status_color}; padding:2px 8px; border-radius:4px;">
                                {rule.get('human_verification_status', 'unreviewed').upper()}
                            </span>
                        </div>
                        <h4 style="color:#F8FAFC; margin-top:10px; margin-bottom:8px;">{rule.get('rule_description')}</h4>
                        <div style="background:#0F172A; padding:12px; border-radius:6px; margin-top:8px; border-left:4px solid #10B981;">
                            <strong style="color:#10B981;">✅ What Creators MUST DO:</strong>
                            <p style="color:#CBD5E1; font-size:0.85rem; margin:4px 0 0 0;">{rule.get('do_guidance')}</p>
                        </div>
                        <div style="background:#1E1618; padding:12px; border-radius:6px; margin-top:8px; border-left:4px solid #EF4444;">
                            <strong style="color:#EF4444;">❌ What Creators MUST AVOID:</strong>
                            <p style="color:#FECACA; font-size:0.85rem; margin:4px 0 0 0;">{rule.get('avoid_guidance')}</p>
                        </div>
                        <div style="display:flex; justify-content:space-between; align-items:center; margin-top:10px; font-size:0.8rem;">
                            <a href="{rule.get('source_url')}" target="_blank" style="color:#38BDF8; text-decoration:none;">🔗 Official Source Reference</a>
                            <span style="color:#64748B;">Engine: {rule.get('extracted_by', 'heuristic')}</span>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )
                # Verification Button
                col_btn1, col_btn2 = st.columns([1, 6])
                with col_btn1:
                    if rule.get("human_verification_status") != "verified":
                        if st.button("Mark Verified", key=f"verif_{rule['id']}"):
                            fetch_api(f"policy/rules/{rule['id']}/verify", method="PATCH", payload={"human_verification_status": "verified"})
                            st.rerun()
        else:
            st.info("No policy rules found matching current criteria. Run a Policy Collection to populate official rules.")

    # ----------------------------------------------------
    # TAB 2: POLICY CHANGES & DIFFS
    # ----------------------------------------------------
    with tab_changes:
        st.subheader("Policy Change Telemetry & Audit Feed")
        st.caption("Tracks additions, modifications, and removals between historical snapshots with automatic importance grading.")

        changes_res = fetch_api("policy/changes")
        changes_list = changes_res.get("data", []) if changes_res.get("success") else []

        if changes_list:
            for change in changes_list:
                imp = change.get("importance_level", "medium").lower()
                badge_style = "color:#EF4444; border:1px solid #EF4444;" if imp == "critical" else ("color:#F59E0B; border:1px solid #F59E0B;" if imp == "high" else "color:#38BDF8; border:1px solid #38BDF8;")

                st.markdown(
                    f"""
                    <div class="ff-card">
                        <div style="display:flex; justify-content:space-between; align-items:center;">
                            <strong>Source ID #{change.get('source_id')}</strong>
                            <span style="{badge_style} font-size:0.75rem; font-weight:700; padding:2px 8px; border-radius:4px;">
                                IMPORTANCE: {imp.upper()}
                            </span>
                        </div>
                        <h4 style="color:#00FF87; margin:6px 0;">{change.get('diff_summary')}</h4>
                        <p style="color:#94A3B8; font-size:0.8rem;">Status: <strong>{change.get('verification_status')}</strong> | Reviewed: {'YES' if change.get('is_reviewed') else 'NO'}</p>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

                # Expandable Diff Details
                with st.expander(f"Inspect Detailed Diffs for Change #{change['id']}"):
                    if change.get("added_sections"):
                        st.markdown("<strong style='color:#10B981;'>+ Added Sections:</strong>", unsafe_allow_html=True)
                        for item in change["added_sections"]:
                            st.markdown(f"> *{item}*")
                    if change.get("modified_sections"):
                        st.markdown("<strong style='color:#38BDF8;'>~ Modified Sections:</strong>", unsafe_allow_html=True)
                        for mod in change["modified_sections"]:
                            st.markdown(f"**Previous:** {mod.get('previous', '')}")
                            st.markdown(f"**Updated:** {mod.get('updated', '')}")
                    if change.get("removed_sections"):
                        st.markdown("<strong style='color:#EF4444;'>- Removed Sections (Flagged for Manual Verification):</strong>", unsafe_allow_html=True)
                        for rem in change["removed_sections"]:
                            st.markdown(f"> *{rem}*")

                    if not change.get("is_reviewed"):
                        st.write("")
                        note_input = st.text_input("Reviewer Notes", key=f"note_{change['id']}", placeholder="e.g. Verified updated terms regarding 3s sports clips.")
                        if st.button("Mark Change as Reviewed", key=f"btn_rev_{change['id']}"):
                            fetch_api(
                                f"policy/changes/{change['id']}/review",
                                method="PATCH",
                                payload={
                                    "is_reviewed": True,
                                    "reviewed_by": "Senior Auditor",
                                    "verification_status": "verified",
                                    "notes": note_input
                                }
                            )
                            st.success("Change marked as verified & reviewed.")
                            st.rerun()
        else:
            st.info("No policy changes recorded yet. Changes appear automatically when consecutive crawls detect textual updates.")

    # ----------------------------------------------------
    # TAB 3: OFFICIAL SOURCE REGISTRY
    # ----------------------------------------------------
    with tab_sources:
        st.subheader("Official Platform Policy Source Registry")
        st.caption("Only authoritative, platform-owned legal and creator documentation pages are queried.")

        sources_res = fetch_api("policy/sources")
        sources_list = sources_res.get("data", []) if sources_res.get("success") else []

        if sources_list:
            for s in sources_list:
                status_badge = "badge-ready" if s.get("last_status") in ["success", "unchanged"] else ("badge-placeholder" if s.get("last_status") == "pending" else "badge-platform")
                st.markdown(
                    f"""
                    <div class="ff-card">
                        <div style="display:flex; justify-content:space-between; align-items:center;">
                            <div>
                                <span class="badge-platform">{s.get('platform', '').upper()}</span>
                                <strong style="color:#F8FAFC; font-size:1.05rem; margin-left:8px;">{s.get('name')}</strong>
                            </div>
                            <span class="{status_badge}">{s.get('last_status', 'pending').upper()}</span>
                        </div>
                        <p style="color:#94A3B8; font-size:0.85rem; margin-top:6px;">{s.get('description', '')}</p>
                        <div style="display:flex; justify-content:space-between; align-items:center; font-size:0.8rem; margin-top:8px;">
                            <a href="{s.get('url')}" target="_blank" style="color:#38BDF8;">🔗 {s.get('url')}</a>
                            <span style="color:#64748B;">Last checked: {s.get('last_crawled_at') or 'Never'}</span>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )
        else:
            st.info("No sources registered yet. They will seed automatically on backend startup.")

    # ----------------------------------------------------
    # TAB 4: SNAPSHOT HISTORY
    # ----------------------------------------------------
    with tab_history:
        st.subheader("Deduplicated Policy Snapshot Archives")
        st.caption("Immutable historical records of platform policy documentation.")

        snaps_res = fetch_api("policy/snapshots?limit=30")
        snaps_list = snaps_res.get("data", []) if snaps_res.get("success") else []

        if snaps_list:
            for snap in snaps_list:
                st.markdown(
                    f"""
                    <div class="ff-card">
                        <div style="display:flex; justify-content:space-between; align-items:center;">
                            <strong style="color:#F8FAFC;">{snap.get('title', 'Policy Snapshot')}</strong>
                            <span class="badge-platform">{snap.get('platform', '').upper()}</span>
                        </div>
                        <div style="color:#94A3B8; font-size:0.8rem; margin:6px 0;">
                            Retrieved: <code>{snap.get('retrieved_at')}</code> | Hash: <code>{snap.get('content_hash', '')[:16]}...</code> | Words: {snap.get('word_count')}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )
                with st.expander(f"View Cleaned Text Extract (#{snap['id']})"):
                    st.text_area("Extracted Text", value=snap.get("cleaned_text", ""), height=200, key=f"snap_txt_{snap['id']}", disabled=True)
        else:
            st.info("No historical snapshots found. Run a Policy Collection to populate the snapshot archive.")
