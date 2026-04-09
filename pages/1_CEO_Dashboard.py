"""CEO Dashboard — Strategic weekly review metrics."""

import streamlit as st
import pandas as pd
import numpy as np
from utils.db import load_sample_data, is_connected, run_query
from utils.helpers import (kpi_card, line_chart, area_chart, heatmap, bar_chart,
                           compute_cohort_retention, compute_wow_change, COLORS, PALETTE)

st.set_page_config(page_title="CEO Dashboard | YoLearn", page_icon="📈", layout="wide")
st.markdown("# 📈 CEO Dashboard")
st.caption("Strategic metrics for weekly leadership review. Every number answers: *are we winning?*")
st.markdown("---")

# ---------------------------------------------------------------------------
# Load data
# ---------------------------------------------------------------------------
if st.session_state.get("data_source") == "sample" or not is_connected():
    data = st.session_state.get("data") or load_sample_data()
    users = data["users"]
    activity = data["daily_activity"]
    sessions = data["sessions"]
    payments = data["payments"]
    tokens = data["token_transactions"]
    progress = data["subtopic_progress"]
    tests = data["test_reports"]
    referrals = data["referrals"]
else:
    st.info("Live DB connected — queries running against Supabase.")
    data = None  # queries will use run_query()

# ---------------------------------------------------------------------------
# Section A: Growth KPIs
# ---------------------------------------------------------------------------
st.markdown("### 🚀 Growth Headline")

if data:
    total_users = len(users)

    # Weekly signups
    users["week"] = pd.to_datetime(users["created_at"]).dt.to_period("W").apply(lambda x: x.start_time)
    weekly_signups = users.groupby("week").size().reset_index(name="signups")
    this_week = weekly_signups["signups"].iloc[-1] if len(weekly_signups) > 0 else 0
    wow_signups = compute_wow_change(weekly_signups["signups"])

    # DAU
    activity["day"] = pd.to_datetime(activity["activity_date"]).dt.date
    dau_series = activity.groupby("day")["user_id"].nunique().reset_index(name="dau")
    latest_dau = dau_series["dau"].iloc[-1] if len(dau_series) > 0 else 0

    # MAU (last 30 days)
    recent_30 = activity[pd.to_datetime(activity["activity_date"]) >= pd.Timestamp.now() - pd.Timedelta(days=30)]
    mau = recent_30["user_id"].nunique()
    stickiness = (latest_dau / mau * 100) if mau > 0 else 0

    # Paying users
    paying = payments["user_id"].nunique() if len(payments) > 0 else 0
    paying_pct = (paying / mau * 100) if mau > 0 else 0

    # Revenue
    payments["week"] = pd.to_datetime(payments["created_at"]).dt.to_period("W").apply(lambda x: x.start_time)
    weekly_rev = payments.groupby("week")["amount"].sum().reset_index(name="revenue")
    total_rev = payments["amount"].sum()
    wow_rev = compute_wow_change(weekly_rev["revenue"]) if len(weekly_rev) > 1 else 0

    c1, c2, c3, c4 = st.columns(4)
    with c1: kpi_card("Total Users", total_users)
    with c2: kpi_card("Weekly Signups", this_week, delta=wow_signups, delta_suffix="% WoW")
    with c3: kpi_card("DAU (Latest)", latest_dau)
    with c4: kpi_card("MAU (30d)", mau)

    c5, c6, c7, c8 = st.columns(4)
    with c5: kpi_card("DAU/MAU Stickiness", f"{stickiness:.1f}%")
    with c6: kpi_card("Paying Users", paying, suffix=f" ({paying_pct:.1f}%)")
    with c7: kpi_card("Total Revenue", total_rev, prefix="₹")
    with c8: kpi_card("Revenue WoW", f"{wow_rev:+.1f}%")

# ---------------------------------------------------------------------------
# Section B: Growth trends
# ---------------------------------------------------------------------------
st.markdown("---")
st.markdown("### 📊 Growth Trends")

if data:
    col1, col2 = st.columns(2)

    with col1:
        # Cumulative user growth
        daily_signups = users.groupby(pd.to_datetime(users["created_at"]).dt.date).size().reset_index(name="new")
        daily_signups.columns = ["day", "new"]
        daily_signups["cumulative"] = daily_signups["new"].cumsum()
        fig = area_chart(daily_signups, "day", "cumulative", "Cumulative User Growth")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        # DAU trend
        fig = line_chart(dau_series, "day", "dau", "Daily Active Users")
        st.plotly_chart(fig, use_container_width=True)

# ---------------------------------------------------------------------------
# Section C: Retention Cohort Heatmap
# ---------------------------------------------------------------------------
st.markdown("---")
st.markdown("### 🔄 Retention Cohort Heatmap")
st.caption("The single most important chart for fundraising. Shows product-market fit.")

if data:
    pivot = compute_cohort_retention(users, activity)
    if not pivot.empty:
        fig = heatmap(pivot, "Weekly Cohort Retention", color_scale="Blues")
        st.plotly_chart(fig, use_container_width=True)

        # D1/D7/D30 summary
        col1, col2, col3 = st.columns(3)
        w1 = pivot["W1"].dropna().mean() * 100 if "W1" in pivot.columns else 0
        w4 = pivot["W4"].dropna().mean() * 100 if "W4" in pivot.columns else 0
        w8 = pivot["W8"].dropna().mean() * 100 if "W8" in pivot.columns else 0
        with col1: kpi_card("Avg Week 1 Retention", f"{w1:.1f}%")
        with col2: kpi_card("Avg Week 4 Retention", f"{w4:.1f}%")
        with col3: kpi_card("Avg Week 8 Retention", f"{w8:.1f}%")

# ---------------------------------------------------------------------------
# Section D: Revenue & Token Economy
# ---------------------------------------------------------------------------
st.markdown("---")
st.markdown("### 💰 Revenue & Token Economy")

if data:
    col1, col2 = st.columns(2)

    with col1:
        if len(weekly_rev) > 0:
            fig = bar_chart(weekly_rev, "week", "revenue", "Weekly Revenue (₹)")
            st.plotly_chart(fig, use_container_width=True)

    with col2:
        # Token flow
        tokens["week"] = pd.to_datetime(tokens["created_at"]).dt.to_period("W").apply(lambda x: x.start_time)
        tok_weekly = tokens.groupby(["week", "type"])["amount"].sum().reset_index()
        fig = bar_chart(tok_weekly, "week", "amount", "Weekly Token Flow", color="type")
        st.plotly_chart(fig, use_container_width=True)

# ---------------------------------------------------------------------------
# Section E: Learning Outcomes
# ---------------------------------------------------------------------------
st.markdown("---")
st.markdown("### 📚 Learning Outcomes — YoLearn's Moat")

if data:
    col1, col2, col3 = st.columns(3)

    with col1:
        weekly_completions = (progress.groupby(
            pd.to_datetime(progress["completed_at"]).dt.to_period("W").apply(lambda x: x.start_time))
            .size().reset_index(name="completions"))
        weekly_completions.columns = ["week", "completions"]
        if len(weekly_completions) > 0:
            fig = line_chart(weekly_completions, "week", "completions", "Subtopic Completions / Week")
            st.plotly_chart(fig, use_container_width=True)

    with col2:
        subj = progress.groupby("subject").size().reset_index(name="count")
        if len(subj) > 0:
            fig = bar_chart(subj.sort_values("count", ascending=True), "count", "subject",
                           "Subject Demand", horizontal=True)
            st.plotly_chart(fig, use_container_width=True)

    with col3:
        if len(tests) > 0:
            fig = line_chart(
                tests.groupby(pd.to_datetime(tests["test_date"]).dt.to_period("W")
                    .apply(lambda x: x.start_time))["score"].mean().reset_index(name="avg_score"),
                "test_date", "avg_score", "Avg Test Score Trend")
            st.plotly_chart(fig, use_container_width=True)

# ---------------------------------------------------------------------------
# Section F: Viral Growth
# ---------------------------------------------------------------------------
st.markdown("---")
st.markdown("### 🔗 Viral Growth")

if data and len(referrals) > 0:
    total_refs = len(referrals)
    converted = referrals["converted"].sum()
    conv_rate = (converted / total_refs * 100) if total_refs > 0 else 0

    # k-factor approximation
    avg_invites = total_refs / users["user_id"].nunique()
    k_factor = avg_invites * (conv_rate / 100)

    c1, c2, c3, c4 = st.columns(4)
    with c1: kpi_card("Total Referrals", total_refs)
    with c2: kpi_card("Converted", converted)
    with c3: kpi_card("Conversion Rate", f"{conv_rate:.1f}%")
    with c4: kpi_card("Viral Coefficient (k)", f"{k_factor:.2f}")
