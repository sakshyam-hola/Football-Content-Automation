"""
FootyFlow AI - Streamlit Dashboard Main Entrypoint
"""
import streamlit as st
from dashboard.styles import FOOTBALL_THEME_CSS
from dashboard.pages.overview import render_overview_page
from dashboard.pages.research import render_research_page
from dashboard.pages.content_studio import render_content_studio_page
from dashboard.pages.video_production import render_video_production_page
from dashboard.pages.monetization import render_monetization_page
from dashboard.pages.policy import render_policy_page
from dashboard.pages.publishing import render_publishing_page
from dashboard.pages.analytics import render_analytics_page
from dashboard.pages.settings import render_settings_page

# Configure Streamlit page settings
st.set_page_config(
    page_title="FootyFlow AI — Football Content Automation",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Inject custom football dark theme styling
st.markdown(FOOTBALL_THEME_CSS, unsafe_allow_html=True)

# Sidebar Navigation
with st.sidebar:
    st.markdown('<div class="ff-brand-title">⚽ FootyFlow AI</div>', unsafe_allow_html=True)
    st.markdown('<div class="ff-brand-subtitle">Football Video Automation</div>', unsafe_allow_html=True)
    
    st.markdown(
        """
        <div style="background: rgba(0, 255, 135, 0.1); border: 1px solid rgba(0, 255, 135, 0.3); border-radius: 6px; padding: 8px 12px; margin-bottom: 20px;">
            <span style="color: #00FF87; font-size: 0.8rem; font-weight: 700;">● SHORT-FORM STUDIO</span><br>
            <span style="color: #94A3B8; font-size: 0.75rem;">Shorts • Reels • TikTok</span>
        </div>
        """,
        unsafe_allow_html=True
    )

    page = st.radio(
        "Navigation",
        options=[
            "Overview",
            "Research",
            "Content Studio",
            "Video Production",
            "Monetization Guardian",
            "Policy Intelligence",
            "Publishing",
            "Analytics",
            "Settings"
        ],
        index=0,
        label_visibility="collapsed"
    )

    st.markdown("---")
    st.markdown(
        """
        <div style="color: #64748B; font-size: 0.75rem; line-height: 1.5;">
            <strong>System:</strong> v0.1.0-alpha<br>
            <strong>Stack:</strong> FastAPI + Streamlit<br>
            <strong>Storage:</strong> SQLite Local<br>
            <strong>AI:</strong> Ollama / Local Models
        </div>
        """,
        unsafe_allow_html=True
    )

# Page Router
if page == "Overview":
    render_overview_page()
elif page == "Research":
    render_research_page()
elif page == "Content Studio":
    render_content_studio_page()
elif page == "Video Production":
    render_video_production_page()
elif page == "Monetization Guardian":
    render_monetization_page()
elif page == "Policy Intelligence":
    render_policy_page()
elif page == "Publishing":
    render_publishing_page()
elif page == "Analytics":
    render_analytics_page()
elif page == "Settings":
    render_settings_page()
