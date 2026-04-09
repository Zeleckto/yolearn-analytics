"""Advanced Insights — Unique analyses that set this project apart."""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from utils.db import load_sample_data, is_connected
from utils.helpers import (kpi_card, line_chart, bar_chart, histogram,
                           compute_token_cliff, compute_companion_stickiness,
                           COLORS, PALETTE)

st.set_page_config(page_title="Advanced Insights | YoLearn", page_icon="🧠", layout="wide")
st.markdown("# 🧠 Advanced Insights")
st.caption("Unique analyses that go beyond standard dashboards — the section that wins the role.")
st.markdown("---")

data = st.session_state.get("data") or load_sample_data()
users = data["users"]
activity = data["daily_activity"]
sessions = data["sessions"]
tokens = data["token_transactions"]
wallets = data["wallets"]
tools = data["tool_usage"]
progress = data["subtopic_progress"]
personas = data["personas"]
notifications = data["notifications"]

# ================================================================
# 1. TOKEN CLIFF ANALYSIS
# ================================================================
st.markdown("### 🪙 1. Token Cliff Analysis")
st.markdown("""
> **Question:** At what token balance do users churn vs. convert?
>
> **Why it matters:** YoLearn gives free tokens at signup. When they run out,
> users hit a "cliff." Finding the exact balance tells the CEO how many free
> tokens to give and when to trigger recharge prompts.
""")

cliff = compute_token_cliff(wallets, activity)

col1, col2 = st.columns(2)

with col1:
    churned = cliff[cliff["segment"] == "Churned"]
    active = cliff[cliff["segment"] == "Active"]
    c1, c2 = st.columns(2)
    with c1: kpi_card("Churned Users", len(churned))
    with c2: kpi_card("Active Users", len(active))

    fig = px.histogram(cliff, x="balance", color="segment", nbins=40, barmode="overlay",
                       color_discrete_map={"Churned": COLORS["danger"], "Active": COLORS["success"]},
                       title="Token Balance: Churned vs Active Users",
                       opacity=0.7)
    fig.update_layout(template="plotly_white", xaxis_title="Token Balance",
                      yaxis_title="Users", title_font_size=16,
                      title_font_color=COLORS["secondary"])
    st.plotly_chart(fig, use_container_width=True)

with col2:
    # Key insight: median balance at churn vs active
    med_churned = churned["balance"].median()
    med_active = active["balance"].median()
    st.markdown("#### Key Findings")
    kpi_card("Median Balance (Churned)", f"{med_churned:.0f} tokens")
    kpi_card("Median Balance (Active)", f"{med_active:.0f} tokens")

    # Critical zone
    pct_25 = churned["balance"].quantile(0.25) if len(churned) > 0 else 0
    pct_75 = churned["balance"].quantile(0.75) if len(churned) > 0 else 0
    st.markdown(f"""
    **Critical Zone:** Users with **{pct_25:.0f}–{pct_75:.0f} tokens** are in the churn danger zone.

    **Recommendation:**
    - Trigger a recharge prompt when balance drops below **{pct_75:.0f} tokens**
    - Offer a small bonus (5 tokens) to users who experienced premium features
      but have low balance
    - Users who never tried premium features need a *discovery nudge*, not a price prompt
    """)

# ================================================================
# 2. COMPANION STICKINESS SCORE
# ================================================================
st.markdown("---")
st.markdown("### 🤖 2. Companion Stickiness Score")
st.markdown("""
> **Question:** Which AI personas create the strongest user retention?
>
> A Stickiness Score of 100 = baseline retention. >100 = this persona retains better
> than average. <100 = worse than average. Directly informs persona investment.
""")

stickiness = compute_companion_stickiness(sessions, users, activity, personas)

col1, col2 = st.columns(2)
with col1:
    fig = px.bar(stickiness.head(15), x="name", y="stickiness_score",
                 color="stickiness_score",
                 color_continuous_scale=["#E74C3C", "#F39C12", "#27AE60"],
                 title="Companion Stickiness Score (100 = baseline)")
    fig.update_layout(template="plotly_white", xaxis_title="Companion",
                      yaxis_title="Stickiness Score",
                      title_font_size=16, title_font_color=COLORS["secondary"])
    fig.add_hline(y=100, line_dash="dash", line_color=COLORS["muted"],
                  annotation_text="Baseline (100)")
    st.plotly_chart(fig, use_container_width=True)

with col2:
    # Hidden gems vs popular
    stickiness["category"] = stickiness.apply(
        lambda r: "⭐ Hidden Gem" if r["stickiness_score"] > 110 and r["users"] < stickiness["users"].median()
        else ("🏆 Star" if r["stickiness_score"] > 110 and r["users"] >= stickiness["users"].median()
              else ("⚠️ Popular but Weak" if r["stickiness_score"] < 90 and r["users"] >= stickiness["users"].median()
                    else "Neutral")),
        axis=1
    )

    st.markdown("#### Companion Categories")
    for _, row in stickiness.iterrows():
        if row["category"] != "Neutral":
            st.markdown(f"**{row['name']}** — {row['category']} "
                        f"(Score: {row['stickiness_score']:.0f}, Users: {row['users']})")

    st.markdown("""
    **Recommendations:**
    - **Hidden Gems:** Promote these companions — they retain well but aren't discovered
    - **Stars:** Feature prominently, these are your best assets
    - **Popular but Weak:** Investigate why retention is low — prompt quality? Wrong audience match?
    """)

# ================================================================
# 3. LEARNING VELOCITY × RETENTION
# ================================================================
st.markdown("---")
st.markdown("### 📚 3. Learning Velocity as Retention Predictor")
st.markdown("""
> **Hypothesis:** Users who complete more subtopics in their first week
> retain significantly longer.
>
> If true, **pedagogical quality IS the growth lever** — invest in better
> teaching AI, not just marketing.
""")

# Compute Week 1 learning velocity per user
users_c = users[["user_id", "created_at"]].copy()
users_c["created_at"] = pd.to_datetime(users_c["created_at"])
prog = progress.copy()
prog["completed_at"] = pd.to_datetime(prog["completed_at"])

merged = prog.merge(users_c, on="user_id")
merged["days_since_signup"] = (merged["completed_at"] - merged["created_at"]).dt.days
week1 = merged[merged["days_since_signup"].between(0, 7)]
w1_velocity = week1.groupby("user_id").size().reset_index(name="w1_completions")

# D30 retention per user
act = activity.copy()
act["activity_date"] = pd.to_datetime(act["activity_date"])
act_merged = act.merge(users_c, on="user_id")
act_merged["days_since"] = (act_merged["activity_date"] - act_merged["created_at"]).dt.days
d30_users = set(act_merged[act_merged["days_since"] >= 30]["user_id"].unique())

all_users = users_c[["user_id"]].copy()
all_users = all_users.merge(w1_velocity, on="user_id", how="left")
all_users["w1_completions"] = all_users["w1_completions"].fillna(0)
all_users["retained_d30"] = all_users["user_id"].isin(d30_users)

# Quartile analysis
all_users["velocity_quartile"] = pd.qcut(
    all_users["w1_completions"].clip(upper=all_users["w1_completions"].quantile(0.99)),
    q=4, labels=["Q1 (Lowest)", "Q2", "Q3", "Q4 (Highest)"],
    duplicates="drop"
)

quartile_ret = all_users.groupby("velocity_quartile", observed=True).agg(
    users=("user_id", "count"),
    d30_retention=("retained_d30", "mean")
).reset_index()
quartile_ret["d30_retention"] = (quartile_ret["d30_retention"] * 100).round(1)

col1, col2 = st.columns(2)
with col1:
    fig = px.bar(quartile_ret, x="velocity_quartile", y="d30_retention",
                 text="d30_retention",
                 color="d30_retention",
                 color_continuous_scale=["#E74C3C", "#F39C12", "#27AE60"],
                 title="D30 Retention by Week 1 Learning Velocity")
    fig.update_layout(template="plotly_white", xaxis_title="Learning Velocity Quartile",
                      yaxis_title="D30 Retention (%)",
                      title_font_size=16, title_font_color=COLORS["secondary"])
    fig.update_traces(texttemplate="%{text}%", textposition="outside")
    st.plotly_chart(fig, use_container_width=True)

with col2:
    q1_ret = quartile_ret.iloc[0]["d30_retention"] if len(quartile_ret) > 0 else 0
    q4_ret = quartile_ret.iloc[-1]["d30_retention"] if len(quartile_ret) > 0 else 0
    lift = q4_ret - q1_ret

    st.markdown("#### Key Findings")
    kpi_card("Q1 (Lowest Velocity) D30 Retention", f"{q1_ret}%")
    kpi_card("Q4 (Highest Velocity) D30 Retention", f"{q4_ret}%")
    kpi_card("Retention Lift (Q4 vs Q1)", f"+{lift:.1f}pp")

    st.markdown(f"""
    **Interpretation:** Users in the highest learning velocity quartile
    retain **{lift:.1f} percentage points better** than the lowest quartile.

    **Recommendation:** If this pattern holds on live data, *learning quality
    is the #1 retention lever*. Prioritize:
    - Better onboarding that gets users to complete their first subtopic fast
    - Companion prompts that guide toward productive learning, not idle chat
    - Streak rewards tied to subtopic completion, not just login
    """)

# ================================================================
# 4. TOOL DISCOVERY FUNNEL
# ================================================================
st.markdown("---")
st.markdown("### 🔍 4. Tool Discovery Funnel")
st.markdown("""
> How many users discover features beyond basic chat? Users who discover 3+ tools
> are hypothesized to spend 4× more tokens.
""")

# First use of each tool per user
if len(tools) > 0:
    tools_c = tools.copy()
    tools_c["created_at"] = pd.to_datetime(tools_c["created_at"])
    first_use = tools_c.groupby(["user_id", "tool_name"])["created_at"].min().reset_index()
    first_use = first_use.sort_values(["user_id", "created_at"])

    # Tools discovered per user
    tool_count = first_use.groupby("user_id")["tool_name"].nunique().reset_index(name="tools_discovered")
    total_chatters = sessions["user_id"].nunique()

    discovery = pd.DataFrame({
        "tools": ["0 (Chat only)", "1 tool", "2 tools", "3 tools", "4+ tools"],
        "users": [
            total_chatters - len(tool_count),
            (tool_count["tools_discovered"] == 1).sum(),
            (tool_count["tools_discovered"] == 2).sum(),
            (tool_count["tools_discovered"] == 3).sum(),
            (tool_count["tools_discovered"] >= 4).sum(),
        ]
    })

    col1, col2 = st.columns(2)
    with col1:
        fig = px.bar(discovery, x="tools", y="users", text="users",
                     color_discrete_sequence=[COLORS["primary"]],
                     title="Tool Discovery Distribution")
        fig.update_layout(template="plotly_white", xaxis_title="Tools Discovered",
                          yaxis_title="Users",
                          title_font_size=16, title_font_color=COLORS["secondary"])
        fig.update_traces(textposition="outside")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        # Token spend by discovery level
        user_tokens = tokens[tokens["type"] == "debit"].groupby("user_id")["amount"].sum().reset_index(name="tokens_spent")
        tool_spend = tool_count.merge(user_tokens, on="user_id", how="left").fillna(0)
        tool_spend["bucket"] = pd.cut(tool_spend["tools_discovered"],
                                       bins=[-1, 0, 1, 2, 3, 100],
                                       labels=["0", "1", "2", "3", "4+"])
        spend_by_tools = tool_spend.groupby("bucket", observed=True)["tokens_spent"].mean().reset_index()

        fig = px.bar(spend_by_tools, x="bucket", y="tokens_spent", text_auto=".0f",
                     color_discrete_sequence=[COLORS["accent"]],
                     title="Avg Token Spend by Tools Discovered")
        fig.update_layout(template="plotly_white", xaxis_title="Tools Discovered",
                          yaxis_title="Avg Tokens Spent",
                          title_font_size=16, title_font_color=COLORS["secondary"])
        st.plotly_chart(fig, use_container_width=True)

    # Discovery order
    st.markdown("#### Tool Discovery Order")
    order = first_use.groupby("user_id").apply(
        lambda g: list(g.sort_values("created_at")["tool_name"])).reset_index(name="order")
    first_tool = order["order"].apply(lambda x: x[0] if len(x) > 0 else None)
    st.markdown(f"**Most common first tool discovered:** `{first_tool.mode().iloc[0]}`")

    second_tool = order["order"].apply(lambda x: x[1] if len(x) > 1 else None).dropna()
    if len(second_tool) > 0:
        st.markdown(f"**Most common second tool discovered:** `{second_tool.mode().iloc[0]}`")

# ================================================================
# 5. NOTIFICATION FATIGUE INDEX
# ================================================================
st.markdown("---")
st.markdown("### 🔔 5. Notification Fatigue Index")
st.markdown("""
> At what notification volume do additional notifications *reduce* sessions?
""")

if len(notifications) > 0:
    notif_c = notifications.copy()
    user_notifs = notif_c.groupby("user_id").agg(
        total_sent=("clicked", "count"),
        total_clicked=("clicked", "sum"),
    ).reset_index()

    user_sessions = sessions.groupby("user_id").size().reset_index(name="total_sessions")
    notif_sessions = user_notifs.merge(user_sessions, on="user_id", how="left").fillna(0)

    # Bin by notification volume
    notif_sessions["notif_bucket"] = pd.cut(
        notif_sessions["total_sent"],
        bins=[0, 5, 10, 15, 20, 25, 100],
        labels=["1-5", "6-10", "11-15", "16-20", "21-25", "25+"]
    )

    fatigue = notif_sessions.groupby("notif_bucket", observed=True).agg(
        avg_sessions=("total_sessions", "mean"),
        avg_ctr=("total_clicked", lambda x: (x.sum() / max(notif_sessions.loc[x.index, "total_sent"].sum(), 1) * 100)),
        users=("user_id", "count"),
    ).reset_index()

    col1, col2 = st.columns(2)
    with col1:
        fig = px.line(fatigue, x="notif_bucket", y="avg_sessions", markers=True,
                      title="Avg Sessions vs Notification Volume",
                      color_discrete_sequence=[COLORS["primary"]])
        fig.update_layout(template="plotly_white",
                          xaxis_title="Notifications Received",
                          yaxis_title="Avg Sessions",
                          title_font_size=16, title_font_color=COLORS["secondary"])
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        fig = px.bar(fatigue, x="notif_bucket", y="avg_ctr",
                     title="CTR vs Notification Volume",
                     color_discrete_sequence=[COLORS["accent"]])
        fig.update_layout(template="plotly_white",
                          xaxis_title="Notifications Received",
                          yaxis_title="Click-Through Rate (%)",
                          title_font_size=16, title_font_color=COLORS["secondary"])
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("""
    **Interpretation:** If the sessions line peaks and then declines, that peak is the
    **optimal notification budget per user**. Sending more notifications past this point
    actively hurts engagement.
    """)

# ================================================================
# 6. CHURN RISK SEGMENTATION
# ================================================================
st.markdown("---")
st.markdown("### ⚠️ 6. Churn Risk Segmentation")
st.markdown("""
> Segment users by churn risk based on recency, token balance, and engagement trend.
> Enables targeted interventions.
""")

act = activity.copy()
act["activity_date"] = pd.to_datetime(act["activity_date"])
last_active = act.groupby("user_id")["activity_date"].max().reset_index(name="last_active")
last_active["days_inactive"] = (pd.Timestamp.now() - last_active["last_active"]).dt.days

# Session trend (last 2 weeks vs prior 2 weeks)
two_weeks = pd.Timestamp.now() - pd.Timedelta(days=14)
four_weeks = pd.Timestamp.now() - pd.Timedelta(days=28)

recent_sess = sessions[pd.to_datetime(sessions["created_at"]) >= two_weeks].groupby("user_id").size().reset_index(name="recent")
prior_sess = sessions[(pd.to_datetime(sessions["created_at"]) >= four_weeks) &
                       (pd.to_datetime(sessions["created_at"]) < two_weeks)].groupby("user_id").size().reset_index(name="prior")

risk = users[["user_id"]].merge(last_active, on="user_id", how="left")
risk = risk.merge(wallets[["user_id", "balance"]], on="user_id", how="left")
risk = risk.merge(recent_sess, on="user_id", how="left").merge(prior_sess, on="user_id", how="left")
risk = risk.fillna({"days_inactive": 999, "balance": 0, "recent": 0, "prior": 0})

def classify_risk(row):
    if row["days_inactive"] > 14:
        return "Churned"
    if row["days_inactive"] > 7 and row["balance"] < 10:
        return "High Risk"
    if row["recent"] < row["prior"] * 0.5:
        return "Medium Risk"
    return "Healthy"

risk["segment"] = risk.apply(classify_risk, axis=1)
seg_counts = risk["segment"].value_counts().reset_index()
seg_counts.columns = ["segment", "users"]

col1, col2 = st.columns(2)
with col1:
    color_map = {"Healthy": COLORS["success"], "Medium Risk": COLORS["accent"],
                 "High Risk": "#E67E22", "Churned": COLORS["danger"]}
    fig = px.pie(seg_counts, names="segment", values="users",
                 color="segment", color_discrete_map=color_map,
                 title="User Risk Segmentation")
    fig.update_layout(template="plotly_white",
                      title_font_size=16, title_font_color=COLORS["secondary"])
    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.markdown("#### Intervention Playbook")
    for _, row in seg_counts.iterrows():
        seg = row["segment"]
        count = row["users"]
        if seg == "High Risk":
            st.markdown(f"🟠 **{seg}** ({count} users): Low balance + declining activity. "
                        "Send free token bonus + personalized content recommendation.")
        elif seg == "Medium Risk":
            st.markdown(f"🟡 **{seg}** ({count} users): Session frequency declining. "
                        "Trigger streak reminder + companion encouragement message.")
        elif seg == "Churned":
            st.markdown(f"🔴 **{seg}** ({count} users): Inactive >14 days. "
                        "Win-back email with 20 free tokens + \"We miss you\" messaging.")
        else:
            st.markdown(f"🟢 **{seg}** ({count} users): Healthy engagement. "
                        "Focus on upselling premium features and referral program.")
