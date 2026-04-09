# YoLearn.ai — Product Analytics Dashboard

> Comprehensive analytics dashboard for YoLearn.ai, built for the CEO and Product team.  
> Analyst Take-Home Project · April 2026

![Python](https://img.shields.io/badge/Python-3.10+-blue) ![Streamlit](https://img.shields.io/badge/Streamlit-1.32+-red) ![License](https://img.shields.io/badge/License-Private-gray)

---

## 🎯 What This Is

A 5-page interactive analytics dashboard covering:

| Page | Audience | Focus |
|------|----------|-------|
| **CEO Dashboard** | Leadership | Growth KPIs, retention cohorts, revenue, learning outcomes |
| **Product Dashboard** | Product team | Activation funnel, engagement depth, feature adoption, gamification |
| **Growth & Monetization** | Biz/Product | Token economy, wallet distribution, referral economics, ARPU |
| **Advanced Insights** | Data/Strategy | Token Cliff, Companion Stickiness, Learning Velocity × Retention |
| **Teacher Marketplace** | Marketplace ops | Supply-side economics, earnings distribution, Gini coefficient |

## 🚀 Quick Start

```bash
# 1. Clone
git clone https://github.com/YOUR_USERNAME/yolearn-analytics.git
cd yolearn-analytics

# 2. Install dependencies
pip install -r requirements.txt

# 3. (Optional) Connect to Supabase
cp .env.example .env
# Edit .env with your Supabase credentials

# 4. Run
streamlit run app.py
```

The dashboard works **out of the box with realistic sample data** — no database needed for demo. Connect to Supabase for live data.

## 📁 Project Structure

```
yolearn-analytics/
├── app.py                          # Main entry point + Home page
├── pages/
│   ├── 1_CEO_Dashboard.py          # Strategic weekly review
│   ├── 2_Product_Dashboard.py      # Tactical daily metrics + gamification
│   ├── 3_Growth_Monetization.py    # Token economy deep-dive
│   ├── 4_Advanced_Insights.py      # 6 unique analyses
│   └── 5_Teacher_Marketplace.py    # Supply-side economics
├── utils/
│   ├── db.py                       # DB connection + sample data generator
│   ├── queries.py                  # SQL queries for live DB
│   └── helpers.py                  # Chart builders + metric computations
├── sql/
│   └── views.sql                   # 14 production-ready SQL views
├── .streamlit/config.toml          # Theme configuration
├── .env.example                    # Environment variable template
├── requirements.txt
└── README.md
```

## 🔑 Key Differentiators

**1. Token Economy Focus**  
YoLearn is pay-as-you-go, not subscription. This dashboard tracks token velocity, sell-through rates, and balance distributions — not MRR/ARR.

**2. Token Cliff Analysis**  
Identifies the exact token balance at which users churn vs. convert — directly actionable for pricing and free-token allocation.

**3. Companion Stickiness Score**  
Ranks AI personas by the retention lift they create, surfacing "hidden gems" (high retention, low discovery) and "popular but weak" companions.

**4. Learning Velocity × Retention Correlation**  
Tests whether faster learners retain better — proving that *pedagogical quality is the growth lever*.

**5. Gamification Analytics**  
XP estimation, streak analysis, and badge progression derived from existing tables — no schema changes needed.

**6. Two-Sided Marketplace Monitoring**  
Includes teacher earnings distribution, Gini coefficient, and student-to-teacher ratio tracking.

## 🗄️ Database Connection

### Option A: Sample Data (Default)
No setup needed. The app generates realistic sample data for 2,500 users across 180 days.

### Option B: Supabase PostgreSQL
1. Copy `.env.example` to `.env`
2. Fill in your Supabase credentials from:  
   `https://supabase.com/dashboard/project/<id>/settings/database`
3. The app auto-detects the connection and switches to live queries

### Option C: Run SQL Views Directly
Use `sql/views.sql` to create 14 materialized views in your Supabase database.

## 📊 Metrics Covered (50+)

**Growth:** Total users, weekly signups, DAU/WAU/MAU, DAU/MAU stickiness, cumulative growth  
**Retention:** Weekly cohort heatmap, D1/D7/D30 rates, resurrection rate  
**Revenue:** Weekly revenue, ARPU, ARPPU, paying user %, recharge frequency  
**Token Economy:** Token flow, sell-through rate, wallet distribution, zero-balance %, feature-level spend  
**Engagement:** Sessions/DAU, messages/session, session duration, tool adoption matrix  
**Funnel:** Signup → Onboarding → First Session → First Tool → First Payment  
**Content:** Subject demand, test scores, subtopic completions, mistake tracking  
**Growth Loops:** Referral codes, conversion rate, viral coefficient, referral revenue attribution  
**Notifications:** CTR by type, session generation rate, fatigue index  
**Gamification:** Streak distribution, XP estimation, badge-like progression  
**Teacher:** Earnings distribution, Gini coefficient, payout velocity, persona performance  
**Advanced:** Token cliff, companion stickiness, learning velocity correlation, churn risk segments

## 🛠️ Tech Stack

- **Frontend:** Streamlit
- **Charts:** Plotly Express + Graph Objects
- **Data:** pandas, numpy
- **Database:** PostgreSQL (Supabase) via SQLAlchemy
- **Config:** python-dotenv

---

*Built to demonstrate product thinking, business model understanding, and analytical depth for the YoLearn.ai analyst role.*
