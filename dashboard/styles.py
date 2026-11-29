"""
FootyFlow AI - Dashboard CSS and Styling
Dark football-inspired aesthetic with pitch-green accents.
"""

FOOTBALL_THEME_CSS = """
<style>
/* Base Theme Tweaks */
:root {
    --pitch-bg: #0A0E14;
    --card-bg: #121824;
    --card-border: #1E293B;
    --accent-green: #00FF87;
    --accent-emerald: #10B981;
    --accent-cyan: #38BDF8;
    --text-primary: #F8FAFC;
    --text-secondary: #94A3B8;
}

/* Global Font & Spacing */
.stApp {
    background-color: var(--pitch-bg);
    color: var(--text-primary);
}

/* Sidebar Customization */
[data-testid="stSidebar"] {
    background-color: #0E141E !important;
    border-right: 1px solid var(--card-border);
}

[data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {
    color: #F8FAFC !important;
}

/* Header Branding */
.ff-brand-title {
    font-size: 1.8rem;
    font-weight: 800;
    letter-spacing: -0.5px;
    background: linear-gradient(135deg, #00FF87 0%, #38BDF8 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 0px;
    padding-bottom: 0px;
}

.ff-brand-subtitle {
    font-size: 0.85rem;
    color: var(--text-secondary);
    margin-top: 2px;
    margin-bottom: 20px;
    text-transform: uppercase;
    letter-spacing: 1px;
}

/* Professional Modern Cards */
.ff-card {
    background: var(--card-bg);
    border: 1px solid var(--card-border);
    border-radius: 10px;
    padding: 20px;
    margin-bottom: 16px;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.25);
    transition: transform 0.2s ease, border-color 0.2s ease;
}

.ff-card:hover {
    border-color: rgba(0, 255, 135, 0.4);
}

.ff-kpi-card {
    background: linear-gradient(180deg, #131B28 0%, #0F1622 100%);
    border: 1px solid var(--card-border);
    border-top: 3px solid var(--accent-green);
    border-radius: 10px;
    padding: 18px 20px;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
}

.ff-kpi-title {
    font-size: 0.85rem;
    font-weight: 600;
    color: var(--text-secondary);
    text-transform: uppercase;
    letter-spacing: 0.5px;
}

.ff-kpi-value {
    font-size: 2.1rem;
    font-weight: 800;
    color: var(--text-primary);
    margin: 4px 0;
}

.ff-kpi-delta {
    font-size: 0.8rem;
    color: var(--accent-green);
    font-weight: 500;
}

/* Status Badges */
.badge-ready {
    background: rgba(16, 185, 129, 0.15);
    color: #10B981;
    border: 1px solid rgba(16, 185, 129, 0.4);
    padding: 3px 8px;
    border-radius: 6px;
    font-size: 0.75rem;
    font-weight: 600;
}

.badge-placeholder {
    background: rgba(245, 158, 11, 0.15);
    color: #F59E0B;
    border: 1px solid rgba(245, 158, 11, 0.4);
    padding: 3px 8px;
    border-radius: 6px;
    font-size: 0.75rem;
    font-weight: 600;
}

.badge-platform {
    background: rgba(56, 189, 248, 0.15);
    color: #38BDF8;
    border: 1px solid rgba(56, 189, 248, 0.4);
    padding: 2px 7px;
    border-radius: 4px;
    font-size: 0.75rem;
    font-weight: 600;
}

/* Agent Pill */
.ff-agent-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 12px;
}

.ff-agent-title {
    font-size: 1.1rem;
    font-weight: 700;
    color: #FFFFFF;
}

.ff-capability-pill {
    display: inline-block;
    background: #1A2230;
    color: #CBD5E1;
    font-size: 0.75rem;
    padding: 3px 8px;
    border-radius: 4px;
    margin: 2px 4px 2px 0;
    border: 1px solid #273549;
}

/* Streamlit button tweaks */
div.stButton > button:first-child {
    background: linear-gradient(135deg, #00FF87 0%, #059669 100%);
    color: #052E16;
    font-weight: 700;
    border: none;
    border-radius: 6px;
    padding: 0.5rem 1.2rem;
    transition: all 0.2s ease;
}

div.stButton > button:first-child:hover {
    background: linear-gradient(135deg, #22C55E 0%, #10B981 100%);
    color: #022010;
    box-shadow: 0 0 12px rgba(0, 255, 135, 0.4);
}
</style>
"""
