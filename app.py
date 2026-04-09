"""
YoLearn.ai Analytics Dashboard
Main entry point — run with: streamlit run app.py
"""

import streamlit as st
from utils.db import is_connected, load_sample_data

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="YoLearn Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Custom CSS
# ---------------------------------------------------------------------------
st.markdown("""
<style>
    .block-container { padding-top: 2rem; }
    [data-testid="stSidebar"] { background: #1B2631; }
    [data-testid="stSidebar"] * { color: #ECF0F1 !important; }
    [data-testid="stSidebar"] .stSelectbox label,
    [data-testid="stSidebar"] .stDateInput label { color: #BDC3C7 !important; }
    h1, h2, h3 { color: #1B4F72; }
    .stTabs [data-baseweb="tab"] { font-weight: 600; }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Sidebar — connection status + data source
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("## 📊 YoLearn Analytics")
    st.markdown("---")

    connected = is_connected()
    if connected:
        st.success("✅ Connected to Supabase")
        data_source = "live"
    else:
        st.info("📦 Using sample data")
        st.caption("Add a `.env` file with your Supabase credentials to connect to live data.")
        data_source = "sample"

    st.markdown("---")
    st.markdown("### Navigation")
    st.page_link("app.py", label="🏠 Home", icon="🏠")
    st.page_link("pages/1_CEO_Dashboard.py", label="📈 CEO Dashboard")
    st.page_link("pages/2_Product_Dashboard.py", label="🔬 Product Dashboard")
    st.page_link("pages/3_Growth_Monetization.py", label="💰 Growth & Monetization")
    st.page_link("pages/4_Advanced_Insights.py", label="🧠 Advanced Insights")
    st.page_link("pages/5_Teacher_Marketplace.py", label="👩‍🏫 Teacher Marketplace")

# Store data source in session
st.session_state["data_source"] = data_source
if data_source == "sample":
    st.session_state["data"] = load_sample_data()

# ---------------------------------------------------------------------------
# Home page content
# ---------------------------------------------------------------------------
st.markdown("""
# 🎓 YoLearn.ai — Product Analytics Dashboard

### The First AI-Native Learning OS — Analytics Command Center

---
""")

col1, col2 = st.columns(2)

with col1:
    st.markdown("""
    #### 📈 CEO Dashboard
    Top-line growth, retention cohorts, revenue, and the metrics that go
    in the seed-deck data room.

    #### 🔬 Product Dashboard
    Activation funnels, engagement depth, feature adoption, content analytics,
    and notification effectiveness.

    #### 💰 Growth & Monetization
    Token economy deep-dive, referral funnels, price sensitivity,
    and paying user cohort analysis.
    """)

with col2:
    st.markdown("""
    #### 🧠 Advanced Insights
    Token Cliff Analysis, Companion Stickiness Score,
    Learning Velocity × Retention, and Tool Discovery Funnel.

    #### 👩‍🏫 Teacher Marketplace
    Supply-side economics, earnings distribution, payout velocity,
    and teacher-to-student ratio tracking.

    #### 🎮 Gamification Layer
    XP/streak analytics, badge progression, leaderboard participation —
    woven into the Product Dashboard.
    """)

st.markdown("---")

# Quick stats if data is loaded
if data_source == "sample":
    data = st.session_state["data"]
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("Total Users", f"{len(data['users']):,}")
    with c2:
        dau = data["daily_activity"]["activity_date"].dt.date.nunique()
        st.metric("Days of Activity Data", f"{dau}")
    with c3:
        st.metric("Total Sessions", f"{len(data['sessions']):,}")
    with c4:
        st.metric("Token Transactions", f"{len(data['token_transactions']):,}")

    st.info("👆 These are **sample data** metrics. Connect to Supabase to see real numbers. Navigate using the sidebar.")

st.markdown("""
---
<div style="text-align:center;color:#95A5A6;font-size:0.85rem">
    YoLearn.ai Analytics Dashboard · Analyst Take-Home Project · April 2026
</div>
""", unsafe_allow_html=True)
