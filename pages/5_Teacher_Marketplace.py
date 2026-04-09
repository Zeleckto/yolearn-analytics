"""Teacher Marketplace — Supply-side economics and health."""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from utils.db import load_sample_data, is_connected
from utils.helpers import kpi_card, bar_chart, histogram, COLORS, PALETTE

st.set_page_config(page_title="Teacher Marketplace | YoLearn", page_icon="👩‍🏫", layout="wide")
st.markdown("# 👩‍🏫 Teacher Marketplace")
st.caption("Supply-side economics — because a healthy marketplace requires monitoring both sides.")
st.markdown("---")

data = st.session_state.get("data") or load_sample_data()
teacher_earnings = data["teacher_earnings"]
personas = data["personas"]
sessions = data["sessions"]
users = data["users"]

# ===========================
# OVERVIEW KPIs
# ===========================
st.markdown("### 📊 Supply-Side Overview")

active_teachers = teacher_earnings["teacher_id"].nunique()
total_earned = teacher_earnings["amount"].sum()
avg_earned = teacher_earnings.groupby("teacher_id")["amount"].sum().mean()
active_students = sessions["user_id"].nunique()
ratio = active_students / max(active_teachers, 1)

c1, c2, c3, c4 = st.columns(4)
with c1: kpi_card("Active Teachers", active_teachers)
with c2: kpi_card("Total Earnings", f"₹{total_earned:,.0f}")
with c3: kpi_card("Avg Earnings / Teacher", f"₹{avg_earned:,.0f}")
with c4: kpi_card("Student:Teacher Ratio", f"{ratio:.0f}:1")

# ===========================
# EARNINGS DISTRIBUTION
# ===========================
st.markdown("---")
st.markdown("### 💰 Earnings Distribution")

teacher_totals = teacher_earnings.groupby("teacher_id")["amount"].sum().reset_index(name="total")
teacher_totals = teacher_totals.sort_values("total", ascending=False)

col1, col2 = st.columns(2)
with col1:
    fig = bar_chart(teacher_totals, "teacher_id", "total", "Total Earnings by Teacher")
    st.plotly_chart(fig, use_container_width=True)

with col2:
    fig = histogram(teacher_totals["total"], "Earnings Distribution Across Teachers",
                    nbins=15, xaxis_title="Total Earnings (₹)")
    st.plotly_chart(fig, use_container_width=True)

# Gini coefficient
sorted_earnings = np.sort(teacher_totals["total"].values)
n = len(sorted_earnings)
if n > 0:
    index = np.arange(1, n + 1)
    gini = (2 * np.sum(index * sorted_earnings) / (n * np.sum(sorted_earnings))) - (n + 1) / n
else:
    gini = 0

col1, col2 = st.columns(2)
with col1:
    kpi_card("Gini Coefficient", f"{gini:.3f}")
    st.caption("0 = perfectly equal, 1 = maximally unequal. >0.5 suggests winner-take-all dynamics.")
with col2:
    # Top earner share
    top_3 = teacher_totals.head(3)["total"].sum()
    top_share = (top_3 / total_earned * 100) if total_earned > 0 else 0
    kpi_card("Top 3 Teachers' Share", f"{top_share:.1f}%")
    st.caption("If top 3 teachers earn >50% of total, the marketplace is too concentrated.")

# ===========================
# EARNINGS TREND
# ===========================
st.markdown("---")
st.markdown("### 📈 Earnings Over Time")

teacher_earnings["week"] = pd.to_datetime(teacher_earnings["date"]).dt.to_period("W").apply(lambda x: x.start_time)
weekly_earn = teacher_earnings.groupby("week").agg(
    total=("amount", "sum"),
    teachers=("teacher_id", "nunique"),
    transactions=("amount", "count"),
).reset_index()

col1, col2 = st.columns(2)
with col1:
    fig = px.line(weekly_earn, x="week", y="total", markers=True,
                  title="Weekly Teacher Earnings (₹)",
                  color_discrete_sequence=[COLORS["success"]])
    fig.update_layout(template="plotly_white", title_font_size=16,
                      title_font_color=COLORS["secondary"])
    st.plotly_chart(fig, use_container_width=True)

with col2:
    fig = px.line(weekly_earn, x="week", y="teachers", markers=True,
                  title="Active Earning Teachers / Week",
                  color_discrete_sequence=[COLORS["primary"]])
    fig.update_layout(template="plotly_white", title_font_size=16,
                      title_font_color=COLORS["secondary"])
    st.plotly_chart(fig, use_container_width=True)

# ===========================
# EARNING TYPE BREAKDOWN
# ===========================
st.markdown("---")
st.markdown("### 🧾 Earning Type Breakdown")

earn_type = teacher_earnings.groupby("type")["amount"].sum().reset_index()
col1, col2 = st.columns(2)
with col1:
    fig = px.pie(earn_type, names="type", values="amount", title="Revenue by Earning Type",
                 color_discrete_sequence=PALETTE)
    fig.update_layout(template="plotly_white", title_font_size=16,
                      title_font_color=COLORS["secondary"])
    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.markdown("#### Marketplace Health Checklist")
    st.markdown(f"""
    | Signal | Status |
    |--------|--------|
    | Active teachers | {active_teachers} |
    | Student:teacher ratio | {ratio:.0f}:1 |
    | Gini coefficient | {gini:.3f} {"🟢" if gini < 0.4 else "🟡" if gini < 0.6 else "🔴"} |
    | Top 3 concentration | {top_share:.1f}% {"🟢" if top_share < 40 else "🟡" if top_share < 60 else "🔴"} |
    | Avg earnings / teacher | ₹{avg_earned:,.0f} |

    **Assessment:** {"Marketplace is healthy and well-distributed." if gini < 0.5 else "Marketplace shows concentration risk — consider incentives for mid-tier teachers."}
    """)

# ===========================
# PERSONA-TEACHER MAPPING
# ===========================
st.markdown("---")
st.markdown("### 🎭 Teacher Personas & Student Sessions")

persona_sessions = sessions.groupby("persona_id").agg(
    sessions=("session_id", "count"),
    students=("user_id", "nunique")
).reset_index()
persona_sessions = persona_sessions.merge(personas, on="persona_id", how="left")
persona_sessions = persona_sessions.sort_values("sessions", ascending=False)

fig = px.scatter(persona_sessions, x="students", y="sessions", text="name",
                 size="sessions", color="category",
                 color_discrete_sequence=PALETTE,
                 title="Persona Performance: Students vs Sessions")
fig.update_layout(template="plotly_white", title_font_size=16,
                  title_font_color=COLORS["secondary"],
                  xaxis_title="Unique Students", yaxis_title="Total Sessions")
fig.update_traces(textposition="top center")
st.plotly_chart(fig, use_container_width=True)
