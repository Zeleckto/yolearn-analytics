"""Growth & Monetization — Token economy deep-dive."""

import streamlit as st
import pandas as pd
import numpy as np
from utils.db import load_sample_data, is_connected
from utils.helpers import (kpi_card, line_chart, bar_chart, histogram,
                           donut_chart, dual_axis_chart, COLORS, PALETTE)

st.set_page_config(page_title="Growth & Monetization | YoLearn", page_icon="💰", layout="wide")
st.markdown("# 💰 Growth & Monetization")
st.caption("Token economy health, conversion funnels, and revenue analytics.")
st.markdown("---")

data = st.session_state.get("data") or load_sample_data()
tokens = data["token_transactions"]
payments = data["payments"]
wallets = data["wallets"]
users = data["users"]
activity = data["daily_activity"]
referrals = data["referrals"]
tools = data["tool_usage"]

# ===========================
# TOKEN ECONOMY KPIs
# ===========================
st.markdown("### 🪙 Token Economy Overview")

total_credits = tokens[tokens["type"] == "credit"]["amount"].sum()
total_debits = tokens[tokens["type"] == "debit"]["amount"].sum()
sell_through = (total_debits / total_credits * 100) if total_credits > 0 else 0
transacting = tokens["user_id"].nunique()
avg_balance = wallets["balance"].mean()
zero_balance = (wallets["balance"] == 0).sum()
zero_pct = (zero_balance / len(wallets) * 100) if len(wallets) > 0 else 0

c1, c2, c3, c4 = st.columns(4)
with c1: kpi_card("Tokens Issued", int(total_credits))
with c2: kpi_card("Tokens Consumed", int(total_debits))
with c3: kpi_card("Sell-Through Rate", f"{sell_through:.1f}%")
with c4: kpi_card("Avg Token Balance", f"{avg_balance:.0f}")

c5, c6, c7, c8 = st.columns(4)
with c5: kpi_card("Transacting Users", transacting)
with c6: kpi_card("Zero-Balance Users", zero_balance, suffix=f" ({zero_pct:.1f}%)")
paying_users = payments["user_id"].nunique() if len(payments) > 0 else 0
with c7: kpi_card("Paying Users (Recharged)", paying_users)
arpu = payments["amount"].sum() / max(activity["user_id"].nunique(), 1) if len(payments) > 0 else 0
with c8: kpi_card("ARPU", f"₹{arpu:.0f}")

# ===========================
# TOKEN FLOW OVER TIME
# ===========================
st.markdown("---")
st.markdown("### 📊 Token Flow Over Time")

tokens["week"] = pd.to_datetime(tokens["created_at"]).dt.to_period("W").apply(lambda x: x.start_time)
tok_weekly = tokens.groupby(["week", "type"])["amount"].sum().reset_index()

col1, col2 = st.columns(2)
with col1:
    fig = bar_chart(tok_weekly, "week", "amount", "Weekly Token Credits vs Debits", color="type")
    st.plotly_chart(fig, use_container_width=True)

with col2:
    # Token source breakdown
    debit_sources = tokens[tokens["type"] == "debit"].groupby("source")["amount"].sum().reset_index()
    debit_sources = debit_sources.sort_values("amount", ascending=False)
    fig = donut_chart(debit_sources["source"].tolist(), debit_sources["amount"].tolist(),
                      "Token Consumption by Feature")
    st.plotly_chart(fig, use_container_width=True)

# ===========================
# WALLET DISTRIBUTION
# ===========================
st.markdown("---")
st.markdown("### 🏦 Wallet Balance Distribution")

col1, col2 = st.columns(2)
with col1:
    fig = histogram(wallets["balance"], "User Token Balance Distribution", nbins=50,
                    xaxis_title="Token Balance")
    st.plotly_chart(fig, use_container_width=True)

with col2:
    # Balance buckets
    bins = [0, 0.1, 10, 25, 50, 100, 500, float("inf")]
    labels = ["0", "1-10", "11-25", "26-50", "51-100", "101-500", "500+"]
    wallets["bucket"] = pd.cut(wallets["balance"], bins=bins, labels=labels, right=True)
    bucket_counts = wallets["bucket"].value_counts().sort_index().reset_index()
    bucket_counts.columns = ["bucket", "users"]
    fig = bar_chart(bucket_counts, "bucket", "users", "Users by Token Balance Bucket")
    st.plotly_chart(fig, use_container_width=True)

# ===========================
# REVENUE ANALYTICS
# ===========================
st.markdown("---")
st.markdown("### 💵 Revenue Analytics")

if len(payments) > 0:
    payments["week"] = pd.to_datetime(payments["created_at"]).dt.to_period("W").apply(lambda x: x.start_time)
    weekly_rev = payments.groupby("week").agg(
        revenue=("amount", "sum"),
        paying_users=("user_id", "nunique")
    ).reset_index()

    col1, col2 = st.columns(2)
    with col1:
        fig = dual_axis_chart(weekly_rev, "week", "revenue", "paying_users",
                              "Revenue (₹)", "Paying Users", "Revenue vs Paying Users")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        # Payment size distribution
        fig = histogram(payments["amount"], "Payment Amount Distribution", nbins=30,
                        xaxis_title="Amount (₹)")
        st.plotly_chart(fig, use_container_width=True)

    # Repeat purchase analysis
    st.markdown("#### 🔁 Repeat Purchase Analysis")
    purchase_counts = payments.groupby("user_id").size().reset_index(name="purchases")
    repeat = (purchase_counts["purchases"] > 1).sum()
    repeat_pct = (repeat / len(purchase_counts) * 100) if len(purchase_counts) > 0 else 0

    c1, c2, c3 = st.columns(3)
    with c1: kpi_card("Users with 1 Purchase", int((purchase_counts["purchases"] == 1).sum()))
    with c2: kpi_card("Users with 2+ Purchases", repeat, suffix=f" ({repeat_pct:.1f}%)")
    arppu = payments["amount"].sum() / max(paying_users, 1)
    with c3: kpi_card("ARPPU", f"₹{arppu:.0f}")

    # Time to first payment
    st.markdown("#### ⏱️ Time to First Payment")
    first_pay = payments.groupby("user_id")["created_at"].min().reset_index(name="first_pay")
    first_pay = first_pay.merge(users[["user_id", "created_at"]], on="user_id")
    first_pay["days_to_pay"] = (pd.to_datetime(first_pay["first_pay"]) -
                                 pd.to_datetime(first_pay["created_at"])).dt.days

    c1, c2 = st.columns(2)
    with c1:
        kpi_card("Median Days to First Payment", f"{first_pay['days_to_pay'].median():.0f}")
    with c2:
        fig = histogram(first_pay["days_to_pay"], "Days from Signup to First Payment",
                        nbins=30, xaxis_title="Days")
        st.plotly_chart(fig, use_container_width=True)
else:
    st.warning("No payment data available.")

# ===========================
# FEATURE-LEVEL TOKEN ROI
# ===========================
st.markdown("---")
st.markdown("### 🎯 Feature-Level Token Revenue")

if len(tools) > 0:
    tool_tokens = tools.groupby("tool_name").agg(
        total_tokens=("tokens_spent", "sum"),
        sessions=("session_id", "count"),
        users=("user_id", "nunique"),
    ).reset_index()
    tool_tokens["tokens_per_session"] = (tool_tokens["total_tokens"] / tool_tokens["sessions"]).round(1)
    tool_tokens = tool_tokens.sort_values("total_tokens", ascending=False)

    col1, col2 = st.columns(2)
    with col1:
        fig = bar_chart(tool_tokens, "tool_name", "total_tokens", "Total Token Spend by Feature")
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        fig = bar_chart(tool_tokens, "tool_name", "tokens_per_session", "Tokens per Session by Feature")
        st.plotly_chart(fig, use_container_width=True)

# ===========================
# REFERRAL ECONOMICS
# ===========================
st.markdown("---")
st.markdown("### 🔗 Referral Economics")

if len(referrals) > 0:
    total_refs = len(referrals)
    converted = referrals["converted"].sum()
    conv_rate = (converted / total_refs * 100) if total_refs > 0 else 0

    # Check if converted users became paying
    converted_users = referrals[referrals["converted"]]["referred_user_id"].tolist()
    ref_paying = payments[payments["user_id"].isin(converted_users)]["user_id"].nunique() if len(payments) > 0 else 0
    ref_revenue = payments[payments["user_id"].isin(converted_users)]["amount"].sum() if len(payments) > 0 else 0

    c1, c2, c3, c4 = st.columns(4)
    with c1: kpi_card("Total Referrals", total_refs)
    with c2: kpi_card("Converted", int(converted))
    with c3: kpi_card("Referred → Paying", ref_paying)
    with c4: kpi_card("Referral Revenue", ref_revenue, prefix="₹")

    # Top referrers
    top_refs = referrals.groupby("referrer_id").agg(
        invited=("referred_user_id", "count"),
        converted=("converted", "sum")
    ).reset_index().sort_values("converted", ascending=False).head(15)
    top_refs["conversion_rate"] = (top_refs["converted"] / top_refs["invited"] * 100).round(1)

    fig = bar_chart(top_refs.head(10), "referrer_id", "converted", "Top 10 Referrers (by Conversions)")
    st.plotly_chart(fig, use_container_width=True)
