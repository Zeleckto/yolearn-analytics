"""Product Dashboard — Tactical daily decision-making metrics."""

import streamlit as st
import pandas as pd
import numpy as np
from utils.db import load_sample_data, is_connected
from utils.helpers import (kpi_card, line_chart, bar_chart, funnel_chart, donut_chart,
                           histogram, compute_activation_funnel, COLORS, PALETTE)

st.set_page_config(page_title="Product Dashboard | YoLearn", page_icon="🔬", layout="wide")
st.markdown("# 🔬 Product Dashboard")
st.caption("Tactical metrics for daily product decisions. Optimized for *what should we build/fix next?*")
st.markdown("---")

# Load data
if st.session_state.get("data_source") == "sample" or not is_connected():
    data = st.session_state.get("data") or load_sample_data()
else:
    data = load_sample_data()  # fallback

users = data["users"]
sessions = data["sessions"]
activity = data["daily_activity"]
tools = data["tool_usage"]
onboarding = data["onboarding"]
payments = data["payments"]
progress = data["subtopic_progress"]
notifications = data["notifications"]
personas = data["personas"]
tests = data["test_reports"]

# ===========================
# ACTIVATION FUNNEL
# ===========================
st.markdown("### 🔻 Activation Funnel")
st.caption("Where do users drop off? The biggest drop = the biggest opportunity.")

funnel = compute_activation_funnel(data)
col1, col2 = st.columns([2, 1])

with col1:
    fig = funnel_chart(funnel["labels"], funnel["values"], "User Activation Funnel")
    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.markdown("**Conversion Rates:**")
    for i in range(1, len(funnel["labels"])):
        prev = funnel["values"][i-1]
        curr = funnel["values"][i]
        rate = (curr / prev * 100) if prev > 0 else 0
        label = f"{funnel['labels'][i-1]} → {funnel['labels'][i]}"
        color = "🟢" if rate > 50 else ("🟡" if rate > 25 else "🔴")
        st.markdown(f"{color} **{label}**: {rate:.1f}%")

    overall = (funnel["values"][-1] / funnel["values"][0] * 100) if funnel["values"][0] > 0 else 0
    st.markdown(f"\n**Full Funnel**: {overall:.1f}%  *(target: >5%)*")

# ===========================
# ENGAGEMENT DEPTH
# ===========================
st.markdown("---")
st.markdown("### 📱 Engagement Depth")

c1, c2, c3, c4 = st.columns(4)

# Sessions per DAU
sessions_per_day = sessions.groupby(["user_id", pd.to_datetime(sessions["created_at"]).dt.date]).size()
avg_sessions_per_dau = sessions_per_day.mean()

# Messages per session
avg_msgs = sessions["message_count"].mean()

# Session duration
avg_dur = sessions["duration_minutes"].median()

# % sessions with tool use
sessions_with_tools = tools["session_id"].nunique()
tool_pct = (sessions_with_tools / len(sessions) * 100) if len(sessions) > 0 else 0

with c1: kpi_card("Avg Sessions / DAU", f"{avg_sessions_per_dau:.1f}")
with c2: kpi_card("Avg Messages / Session", f"{avg_msgs:.1f}")
with c3: kpi_card("Median Session Duration", f"{avg_dur:.0f} min")
with c4: kpi_card("Sessions with Tool Use", f"{tool_pct:.1f}%")

col1, col2 = st.columns(2)

with col1:
    # Session duration distribution
    fig = histogram(sessions["duration_minutes"], "Session Duration Distribution",
                    nbins=40, xaxis_title="Minutes")
    st.plotly_chart(fig, use_container_width=True)

with col2:
    # Messages per session distribution
    fig = histogram(sessions["message_count"], "Messages per Session Distribution",
                    nbins=30, xaxis_title="Messages")
    st.plotly_chart(fig, use_container_width=True)

# ===========================
# FEATURE ADOPTION
# ===========================
st.markdown("---")
st.markdown("### 🧰 Feature / Tool Adoption")

col1, col2 = st.columns(2)

with col1:
    tool_counts = tools.groupby("tool_name").agg(
        uses=("session_id", "count"),
        unique_users=("user_id", "nunique")
    ).reset_index().sort_values("uses", ascending=True)

    fig = bar_chart(tool_counts, "uses", "tool_name", "Tool Usage (Total Sessions)", horizontal=True)
    st.plotly_chart(fig, use_container_width=True)

with col2:
    fig = donut_chart(tool_counts["tool_name"].tolist(), tool_counts["unique_users"].tolist(),
                      "Unique Users per Tool")
    st.plotly_chart(fig, use_container_width=True)

# ===========================
# COMPANION / PERSONA ANALYTICS
# ===========================
st.markdown("---")
st.markdown("### 🤖 Companion Analytics")

persona_sessions = sessions.groupby("persona_id").agg(
    session_count=("session_id", "count"),
    unique_users=("user_id", "nunique"),
    avg_duration=("duration_minutes", "mean"),
    avg_messages=("message_count", "mean"),
).reset_index()

persona_sessions = persona_sessions.merge(personas, on="persona_id", how="left")
persona_sessions = persona_sessions.sort_values("session_count", ascending=False)

col1, col2 = st.columns(2)

with col1:
    fig = bar_chart(persona_sessions.head(10), "name", "session_count",
                    "Top Companions by Sessions")
    st.plotly_chart(fig, use_container_width=True)

with col2:
    fig = bar_chart(persona_sessions.head(10), "name", "avg_messages",
                    "Avg Messages per Session by Companion")
    st.plotly_chart(fig, use_container_width=True)

# ===========================
# CONTENT & PEDAGOGY
# ===========================
st.markdown("---")
st.markdown("### 📖 Content & Pedagogy")

col1, col2 = st.columns(2)

with col1:
    subj = progress.groupby("subject").agg(
        completions=("subtopic_id", "count"),
        learners=("user_id", "nunique"),
        avg_score=("score", "mean")
    ).reset_index()
    fig = bar_chart(subj, "subject", "completions", "Subtopic Completions by Subject")
    st.plotly_chart(fig, use_container_width=True)

with col2:
    if len(tests) > 0:
        test_subj = tests.groupby("subject")["score"].mean().reset_index()
        fig = bar_chart(test_subj, "subject", "score", "Avg Test Score by Subject")
        st.plotly_chart(fig, use_container_width=True)

# ===========================
# NOTIFICATION EFFECTIVENESS
# ===========================
st.markdown("---")
st.markdown("### 🔔 Notification Effectiveness")

if len(notifications) > 0:
    notif_stats = notifications.groupby("type").agg(
        sent=("user_id", "count"),
        clicked=("clicked", "sum"),
        sessions=("led_to_session", "sum"),
    ).reset_index()
    notif_stats["ctr"] = (notif_stats["clicked"] / notif_stats["sent"] * 100).round(1)
    notif_stats["session_rate"] = (notif_stats["sessions"] / notif_stats["sent"] * 100).round(1)

    col1, col2 = st.columns(2)
    with col1:
        fig = bar_chart(notif_stats, "type", "ctr", "Click-Through Rate by Notification Type (%)")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        fig = bar_chart(notif_stats, "type", "session_rate",
                        "Notification → Session Rate by Type (%)")
        st.plotly_chart(fig, use_container_width=True)

# ===========================
# GAMIFICATION ANALYTICS (derived)
# ===========================
st.markdown("---")
st.markdown("### 🎮 Gamification Analytics (Derived)")
st.caption("XP and streaks computed from existing activity data — no new tables needed for v1.")

# Streaks
activity_sorted = activity.sort_values(["user_id", "activity_date"])
activity_sorted["day"] = pd.to_datetime(activity_sorted["activity_date"]).dt.date

def compute_max_streak(group):
    days = sorted(group["day"].unique())
    if len(days) == 0:
        return 0
    max_s = current = 1
    for i in range(1, len(days)):
        if (days[i] - days[i-1]).days == 1:
            current += 1
            max_s = max(max_s, current)
        else:
            current = 1
    return max_s

streaks = activity_sorted.groupby("user_id").apply(compute_max_streak).reset_index(name="max_streak")

col1, col2, col3 = st.columns(3)
with col1: kpi_card("Users with 7+ Day Streak", int((streaks["max_streak"] >= 7).sum()))
with col2: kpi_card("Users with 30+ Day Streak", int((streaks["max_streak"] >= 30).sum()))
with col3: kpi_card("Avg Max Streak", f"{streaks['max_streak'].mean():.1f} days")

col1, col2 = st.columns(2)
with col1:
    fig = histogram(streaks["max_streak"], "Max Streak Distribution", nbins=30,
                    xaxis_title="Streak Length (Days)")
    st.plotly_chart(fig, use_container_width=True)

with col2:
    # XP estimation
    xp = pd.DataFrame({"user_id": users["user_id"]})
    session_xp = sessions.groupby("user_id").size() * 10
    progress_xp = progress.groupby("user_id").size() * 50
    test_xp = tests.groupby("user_id").size() * 100
    tool_xp = tools.groupby("user_id")["tool_name"].nunique() * 25

    xp = xp.set_index("user_id")
    xp["total_xp"] = (session_xp.reindex(xp.index, fill_value=0) +
                       progress_xp.reindex(xp.index, fill_value=0) +
                       test_xp.reindex(xp.index, fill_value=0) +
                       tool_xp.reindex(xp.index, fill_value=0))
    xp = xp.reset_index()

    fig = histogram(xp["total_xp"], "Estimated XP Distribution", nbins=40,
                    xaxis_title="Total XP")
    st.plotly_chart(fig, use_container_width=True)
