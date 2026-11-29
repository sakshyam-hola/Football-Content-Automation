"""
FootyFlow AI - Football Research Dashboard (Phase 3)
Interactive discovery engine for viral football narratives, fact verification evidence,
multi-source corroboration, creative vertical video angles, and Policy Intelligence screening.
"""
import streamlit as st
from dashboard.components import render_page_header, render_kpi_card, fetch_api


def render_research_page():
    render_page_header(
        title="Football Research Agent",
        subtitle="Discovers trending football storylines, fact-checks claims, generates 9:16 vertical angles, and screens Policy rules.",
        badge="Phase 3: Operational"
    )

    # 1. Fetch Categories for Filters and Counts
    cat_res = fetch_api("research/categories")
    categories_list = cat_res.get("data", []) if cat_res.get("success") else []
    cat_name_to_id = {c["name"]: c["category_id"] for c in categories_list}
    cat_id_to_name = {c["category_id"]: c["name"] for c in categories_list}

    # Fetch Research Topics
    topics_res = fetch_api("research/topics?limit=100")
    all_topics = topics_res.get("data", []) if topics_res.get("success") else []

    total_topics = len(all_topics)
    approved_count = sum(1 for t in all_topics if t.get("approval_status") == "approved")
    rumours_count = sum(1 for t in all_topics if t.get("is_rumour") == 1)
    verified_count = sum(1 for t in all_topics if t.get("verification_status") == "verified_multi_source")

    # Render KPI Header Tiles
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("Discovered Topics", str(total_topics), subtitle="Total Ingested", delta="● Live Queue")
    with c2:
        render_kpi_card("Approved Topics", str(approved_count), subtitle="Ready for Scripting", delta="● Production")
    with c3:
        render_kpi_card("Multi-Source Verified", str(verified_count), subtitle="Corroborated Facts", delta="● High Integrity")
    with c4:
        render_kpi_card("Transfer Rumours", str(rumours_count), subtitle="Speculation Labeled", delta="▲ Discussion")

    st.write("")

    # 2. Controls & Discovery Expander
    with st.expander("⚡ Discover New Football Topics (Run AI Research Scout)", expanded=False):
        st.markdown(
            """
            <p style="color:#94A3B8; font-size:0.85rem;">
                The agent will fetch reliable official and sports journalism feeds (BBC Sport, Sky Sports, UEFA, FIFA, The Guardian), 
                extract football entities, eliminate duplicates, cross-verify claims, generate 2-4 distinct vertical angles, 
                compute a transparent 6-factor interest score, and evaluate Policy Intelligence rules.
            </p>
            """,
            unsafe_allow_html=True
        )
        col_disc1, col_disc2, col_disc3 = st.columns([3, 2, 2])
        with col_disc1:
            selected_cat_names = st.multiselect(
                "Filter Specific Categories (Leave empty for all enabled)",
                options=[c["name"] for c in categories_list if c.get("is_enabled")],
                default=[]
            )
        with col_disc2:
            max_items = st.slider("Max Discovery Batch", 5, 20, 10)
        with col_disc3:
            st.write("")
            st.write("")
            if st.button("🚀 Run Football Discovery"):
                chosen_cat_ids = [cat_name_to_id[name] for name in selected_cat_names if name in cat_name_to_id]
                with st.spinner("Scouting reliable football feeds and synthesizing content angles..."):
                    res = fetch_api(
                        "research/discover",
                        method="POST",
                        payload={
                            "category_ids": chosen_cat_ids if chosen_cat_ids else None,
                            "max_topics": max_items,
                            "force_refresh": False
                        }
                    )
                    if res.get("success"):
                        data = res["data"]
                        st.success(
                            f"✅ Discovery complete! Articles Scouted: {data.get('articles_collected', 0)} | "
                            f"New Topics: {data.get('topics_discovered', 0)} | "
                            f"Duplicates Skipped: {data.get('duplicates_skipped', 0)}"
                        )
                        st.rerun()
                    else:
                        st.error(f"Discovery error: {res.get('error')}")

    st.write("")

    # 3. Main Multi-Tab Interface
    tab_feed, tab_categories, tab_sources = st.tabs([
        "📰 Research Topics Feed",
        "⚙️ Category Management (12 Categories)",
        "🌐 Research Sources Registry"
    ])

    # ----------------------------------------------------
    # TAB 1: TOPICS FEED
    # ----------------------------------------------------
    with tab_feed:
        st.subheader("Discovered Football Research Feed")
        st.caption("Review fact-checked football narratives, select creative vertical video angles, and approve topics for scripting.")

        # Filters
        f1, f2, f3, f4 = st.columns([3, 2, 2, 3])
        with f1:
            filter_cat_name = st.selectbox(
                "Category",
                ["All Categories"] + [c["name"] for c in categories_list],
                index=0
            )
        with f2:
            filter_status = st.selectbox(
                "Approval Status",
                ["All", "Pending", "Approved", "Rejected"],
                index=0
            )
        with f3:
            filter_verif = st.selectbox(
                "Verification",
                ["All", "Multi-Source Verified", "Speculation / Rumour", "Single Source"],
                index=0
            )
        with f4:
            search_query = st.text_input("🔍 Search Topic, Entity, or Club", placeholder="e.g. Real Madrid, Yamal, tactics...")

        # Filter topics locally or via query
        filtered_topics = all_topics

        if filter_cat_name != "All Categories":
            cat_id = cat_name_to_id.get(filter_cat_name)
            filtered_topics = [t for t in filtered_topics if t.get("category_id") == cat_id]

        if filter_status != "All":
            filtered_topics = [t for t in filtered_topics if t.get("approval_status", "").lower() == filter_status.lower()]

        if filter_verif == "Multi-Source Verified":
            filtered_topics = [t for t in filtered_topics if t.get("verification_status") == "verified_multi_source"]
        elif filter_verif == "Speculation / Rumour":
            filtered_topics = [t for t in filtered_topics if t.get("is_rumour") == 1]
        elif filter_verif == "Single Source":
            filtered_topics = [t for t in filtered_topics if t.get("verification_status") == "single_source"]

        if search_query.strip():
            sq = search_query.strip().lower()
            filtered_topics = [
                t for t in filtered_topics
                if sq in t.get("title", "").lower()
                or sq in t.get("summary", "").lower()
                or sq in (t.get("primary_entity") or "").lower()
            ]

        if filtered_topics:
            st.caption(f"Showing **{len(filtered_topics)}** topic(s):")
            for topic in filtered_topics:
                t_id = topic["id"]
                score = topic.get("trend_score", 7.5)
                status = topic.get("approval_status", "pending")
                is_rumour = bool(topic.get("is_rumour", 0))
                verif_stat = topic.get("verification_status", "unverified")

                # Status & Rumour badges
                verif_badge_color = "#10B981" if verif_stat == "verified_multi_source" else ("#F59E0B" if is_rumour else "#38BDF8")
                verif_label = "VERIFIED (MULTI-SOURCE)" if verif_stat == "verified_multi_source" else ("TRANSFER SPECULATION" if is_rumour else "SINGLE SOURCE")

                approval_badge = "badge-ready" if status == "approved" else ("badge-placeholder" if status == "pending" else "badge-platform")

                st.markdown(
                    f"""
                    <div class="ff-card">
                        <div style="display:flex; justify-content:space-between; align-items:flex-start;">
                            <div>
                                <span class="badge-platform">{topic.get('competition', 'General Football').upper()}</span>
                                <span class="ff-capability-pill">{topic.get('category', 'News')}</span>
                                <span style="color:{verif_badge_color}; border:1px solid {verif_badge_color}; padding:2px 7px; border-radius:4px; font-size:0.75rem; font-weight:700; margin-left:6px;">
                                    {verif_label}
                                </span>
                            </div>
                            <div style="text-align:right;">
                                <span style="font-size:1.2rem; font-weight:800; color:#00FF87;">★ {score} / 10</span>
                                <br><span class="{approval_badge}">{status.upper()}</span>
                            </div>
                        </div>
                        <h3 style="color:#F8FAFC; margin:10px 0 6px 0;">{topic.get('title')}</h3>
                        <p style="color:#94A3B8; font-size:0.9rem; margin-bottom:12px;">{topic.get('summary')}</p>
                        <div style="color:#CBD5E1; font-size:0.8rem; margin-bottom:10px;">
                            <strong>Primary Subject:</strong> <span style="color:#00FF87;">{topic.get('primary_entity') or 'Football'}</span>
                            &nbsp;|&nbsp; <strong>Entities:</strong> {', '.join(topic.get('entities', [])[:5]) or 'Football'}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

                # Expandable Deep Details
                with st.expander(f"🎬 View Video Angles, Claim Evidence & Policy Checks (Topic #{t_id})"):
                    col_det1, col_det2 = st.columns([1, 1])

                    with col_det1:
                        # Original Video Angles
                        st.markdown("<h5 style='color:#00FF87;'>🎯 Original Vertical Video Angles</h5>", unsafe_allow_html=True)
                        angles = topic.get("video_angles", [])
                        if angles:
                            for idx, a in enumerate(angles, 1):
                                st.markdown(
                                    f"""
                                    <div style="background:#0F172A; border:1px solid #1E293B; border-radius:6px; padding:10px; margin-bottom:8px;">
                                        <strong style="color:#38BDF8;">Angle {idx}: {a.get('angle_title')}</strong>
                                        <p style="color:#F8FAFC; font-size:0.85rem; margin:4px 0;"><strong>Hook:</strong> "{a.get('hook_concept')}"</p>
                                        <span style="color:#94A3B8; font-size:0.75rem;">Strategy: {a.get('retention_strategy')}</span>
                                    </div>
                                    """,
                                    unsafe_allow_html=True
                                )
                        else:
                            st.caption("No video angles generated yet.")

                        if st.button("🔄 Regenerate Angles", key=f"regen_{t_id}"):
                            regen_res = fetch_api(f"research/topics/{t_id}/angles", method="POST")
                            if regen_res.get("success"):
                                st.success("Video angles regenerated!")
                                st.rerun()

                    with col_det2:
                        # Claims & Evidence
                        st.markdown("<h5 style='color:#38BDF8;'>🔍 Claims & Source Attribution</h5>", unsafe_allow_html=True)
                        claims = topic.get("claim_evidence", [])
                        for c in claims:
                            st.markdown(
                                f"""
                                <div style="background:#131B26; padding:8px 12px; border-radius:6px; margin-bottom:6px; border-left:3px solid #38BDF8;">
                                    <div style="font-size:0.85rem; color:#F8FAFC;">"{c.get('claim')}"</div>
                                    <div style="font-size:0.75rem; color:#64748B; margin-top:2px;">
                                        Source: <a href="{c.get('source_url')}" target="_blank" style="color:#38BDF8;">{c.get('source_name')}</a>
                                    </div>
                                </div>
                                """,
                                unsafe_allow_html=True
                            )

                        # Policy Intelligence Checks
                        st.markdown("<h5 style='color:#F59E0B;'>🛡️ Policy Intelligence Pre-Screening</h5>", unsafe_allow_html=True)
                        pflags = topic.get("policy_flags", [])
                        if pflags:
                            for pf in pflags:
                                st.markdown(
                                    f"""
                                    <div style="background:#1E1618; border:1px solid #372124; padding:8px 12px; border-radius:6px; margin-bottom:6px;">
                                        <strong style="color:#F87171; font-size:0.85rem;">⚠️ {pf.get('title')}</strong>
                                        <p style="color:#CBD5E1; font-size:0.8rem; margin:2px 0;">{pf.get('notice')}</p>
                                        <div style="color:#94A3B8; font-size:0.75rem;">Guidance: {pf.get('guidance')}</div>
                                    </div>
                                    """,
                                    unsafe_allow_html=True
                                )

                    # Action buttons
                    st.divider()
                    col_act1, col_act2, col_act3 = st.columns([2, 2, 4])
                    with col_act1:
                        if status != "approved":
                            if st.button("✅ Approve for Scripting", key=f"app_{t_id}"):
                                fetch_api(f"research/topics/{t_id}/status", method="PATCH", payload={"approval_status": "approved"})
                                st.success("Topic approved for production!")
                                st.rerun()
                    with col_act2:
                        if status != "rejected":
                            if st.button("❌ Reject Topic", key=f"rej_{t_id}"):
                                fetch_api(f"research/topics/{t_id}/status", method="PATCH", payload={"approval_status": "rejected"})
                                st.info("Topic marked as rejected.")
                                st.rerun()
                    with col_act3:
                        # Score breakdown expander
                        sb = topic.get("score_breakdown", {})
                        if sb:
                            st.caption(
                                f"Score Breakdown: Audience: {sb.get('audience_interest')}/10 | Storytelling: {sb.get('storytelling_potential')}/10 | "
                                f"Info: {sb.get('information_availability')}/10 | Timeliness: {sb.get('timeliness')}/10 | Originality: {sb.get('originality')}/10"
                            )
        else:
            st.info("No research topics match your filter. Click 'Discover New Football Topics' above to scout feeds.")

    # ----------------------------------------------------
    # TAB 2: CATEGORY MANAGEMENT (12 CATEGORIES)
    # ----------------------------------------------------
    with tab_categories:
        st.subheader("Football Research Categories (12 Categories)")
        st.caption("Enable or disable specific narrative categories and adjust priority weights for topic discovery.")

        if categories_list:
            for cat in categories_list:
                cid = cat["category_id"]
                cname = cat["name"]
                cdesc = cat.get("description", "")
                is_en = bool(cat.get("is_enabled", 1))

                col_c1, col_c2, col_c3 = st.columns([4, 2, 2])
                with col_c1:
                    st.markdown(f"**{cname}** (`{cid}`)")
                    st.caption(cdesc)
                with col_c2:
                    current_weight = float(cat.get("priority_weight", 1.0))
                    new_weight = st.slider(f"Priority Weight", 0.5, 2.0, current_weight, 0.1, key=f"w_{cid}")
                with col_c3:
                    st.write("")
                    new_state = st.toggle("Enabled", value=is_en, key=f"tog_{cid}")
                    if new_state != is_en or new_weight != current_weight:
                        if st.button("Save", key=f"save_{cid}"):
                            fetch_api(
                                f"research/categories/{cid}",
                                method="PATCH",
                                payload={"is_enabled": new_state, "priority_weight": new_weight}
                            )
                            st.success(f"Updated {cname}!")
                            st.rerun()
                st.markdown("---")

    # ----------------------------------------------------
    # TAB 3: SOURCES REGISTRY
    # ----------------------------------------------------
    with tab_sources:
        st.subheader("Reliable Research Sources Registry")
        st.caption("Configured high-reputation sports feeds prioritizing official football governing bodies and reputable journalism.")

        srcs_res = fetch_api("research/sources")
        srcs_list = srcs_res.get("data", []) if srcs_res.get("success") else []

        if srcs_list:
            for src in srcs_list:
                sid = src["id"]
                badge_class = "badge-ready" if src.get("is_active") else "badge-placeholder"
                tier_badge = "badge-platform"

                col_s1, col_s2 = st.columns([5, 2])
                with col_s1:
                    st.markdown(
                        f"""
                        <div class="ff-card" style="padding:14px; margin-bottom:8px;">
                            <div style="display:flex; justify-content:space-between; align-items:center;">
                                <strong>{src['name']}</strong>
                                <div>
                                    <span class="{tier_badge}">{src.get('reliability_tier', 'tier_1').replace('_', ' ').upper()}</span>
                                    <span class="{badge_class}">{'ACTIVE' if src.get('is_active') else 'PAUSED'}</span>
                                </div>
                            </div>
                            <p style="color:#94A3B8; font-size:0.85rem; margin:6px 0 4px 0;">{src.get('description', '')}</p>
                            <div style="font-size:0.75rem; color:#64748B;">
                                Feed URL: <code>{src['url']}</code> | Last status: {src.get('last_status', 'pending')}
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )
                with col_s2:
                    st.write("")
                    st.write("")
                    toggle_label = "Pause Feed" if src.get("is_active") else "Activate Feed"
                    if st.button(toggle_label, key=f"togs_{sid}"):
                        fetch_api(f"research/sources/{sid}/toggle", method="PATCH", payload={"is_active": not src.get("is_active")})
                        st.rerun()
