"""
Reusable chart builders and metric computation helpers.
"""

import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

# ---------------------------------------------------------------------------
# Color palette
# ---------------------------------------------------------------------------
COLORS = {
    "primary": "#2E86C1",
    "secondary": "#1B4F72",
    "accent": "#F39C12",
    "success": "#27AE60",
    "danger": "#E74C3C",
    "muted": "#95A5A6",
    "bg_card": "#F8F9FA",
}

PALETTE = ["#2E86C1", "#E74C3C", "#27AE60", "#F39C12", "#8E44AD",
           "#1ABC9C", "#E67E22", "#3498DB", "#9B59B6", "#2ECC71"]


# ---------------------------------------------------------------------------
# KPI card
# ---------------------------------------------------------------------------
def kpi_card(label: str, value, delta=None, delta_suffix="", prefix="", suffix=""):
    """Render a styled KPI metric card."""
    val_str = f"{prefix}{value:,.0f}{suffix}" if isinstance(value, (int, float, np.integer, np.floating)) else f"{prefix}{value}{suffix}"
    delta_html = ""
    if delta is not None:
        color = COLORS["success"] if delta >= 0 else COLORS["danger"]
        arrow = "&#9650;" if delta >= 0 else "&#9660;"
        delta_html = f'<div style="font-size:0.85rem;color:{color};margin-top:2px">{arrow} {abs(delta):,.1f}{delta_suffix}</div>'

    st.markdown(f"""
    <div style="background:{COLORS['bg_card']};border-radius:12px;padding:18px 20px;
                border-left:4px solid {COLORS['primary']};margin-bottom:8px">
        <div style="font-size:0.8rem;color:{COLORS['muted']};text-transform:uppercase;
                    letter-spacing:0.5px;font-weight:600">{label}</div>
        <div style="font-size:1.8rem;font-weight:700;color:{COLORS['secondary']};
                    margin-top:4px">{val_str}</div>
        {delta_html}
    </div>""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Chart builders
# ---------------------------------------------------------------------------
def line_chart(df, x, y, title="", color=None, labels=None):
    fig = px.line(df, x=x, y=y, title=title, color=color, labels=labels,
                  color_discrete_sequence=PALETTE)
    fig.update_layout(
        template="plotly_white", hovermode="x unified",
        margin=dict(l=40, r=20, t=50, b=40),
        title_font_size=16, title_font_color=COLORS["secondary"],
        legend=dict(orientation="h", y=-0.15),
    )
    fig.update_traces(line_width=2.5)
    return fig


def bar_chart(df, x, y, title="", color=None, horizontal=False, text_auto=True):
    fn = px.bar
    kwargs = dict(x=x, y=y, title=title, color=color, text_auto=text_auto,
                  color_discrete_sequence=PALETTE)
    if horizontal:
        kwargs["orientation"] = "h"
    fig = fn(df, **kwargs)
    fig.update_layout(
        template="plotly_white",
        margin=dict(l=40, r=20, t=50, b=40),
        title_font_size=16, title_font_color=COLORS["secondary"],
    )
    return fig


def area_chart(df, x, y, title=""):
    fig = px.area(df, x=x, y=y, title=title, color_discrete_sequence=[COLORS["primary"]])
    fig.update_layout(
        template="plotly_white", hovermode="x unified",
        margin=dict(l=40, r=20, t=50, b=40),
        title_font_size=16, title_font_color=COLORS["secondary"],
    )
    return fig


def heatmap(df_pivot, title="", color_scale="Blues"):
    fig = go.Figure(data=go.Heatmap(
        z=df_pivot.values,
        x=[str(c) for c in df_pivot.columns],
        y=[str(i) for i in df_pivot.index],
        colorscale=color_scale,
        text=np.round(df_pivot.values * 100, 1),
        texttemplate="%{text}%",
        textfont={"size": 10},
        hovertemplate="Cohort: %{y}<br>Week %{x}<br>Retention: %{text}%<extra></extra>",
    ))
    fig.update_layout(
        title=title, template="plotly_white",
        margin=dict(l=100, r=20, t=50, b=40),
        title_font_size=16, title_font_color=COLORS["secondary"],
        xaxis_title="Weeks Since Signup",
        yaxis_title="Cohort Week",
        yaxis=dict(autorange="reversed"),
    )
    return fig


def funnel_chart(labels, values, title=""):
    fig = go.Figure(go.Funnel(
        y=labels, x=values,
        textinfo="value+percent initial",
        marker=dict(color=PALETTE[:len(labels)]),
        connector=dict(line=dict(color=COLORS["muted"], width=1)),
    ))
    fig.update_layout(
        title=title, template="plotly_white",
        margin=dict(l=20, r=20, t=50, b=20),
        title_font_size=16, title_font_color=COLORS["secondary"],
    )
    return fig


def donut_chart(labels, values, title=""):
    fig = go.Figure(data=[go.Pie(labels=labels, values=values, hole=0.5)])
    fig.update_layout(
        title=title, template="plotly_white",
        margin=dict(l=20, r=20, t=50, b=20),
        title_font_size=16, title_font_color=COLORS["secondary"],
        showlegend=True,
    )
    fig.update_traces(marker=dict(colors=PALETTE[:len(labels)]))
    return fig


def histogram(series, title="", nbins=30, xaxis_title=""):
    fig = px.histogram(series, nbins=nbins, title=title,
                       color_discrete_sequence=[COLORS["primary"]])
    fig.update_layout(
        template="plotly_white",
        margin=dict(l=40, r=20, t=50, b=40),
        title_font_size=16, title_font_color=COLORS["secondary"],
        xaxis_title=xaxis_title, yaxis_title="Count",
        showlegend=False,
    )
    return fig


def dual_axis_chart(df, x, y1, y2, name1="", name2="", title=""):
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Bar(x=df[x], y=df[y1], name=name1,
                         marker_color=COLORS["primary"], opacity=0.7),
                  secondary_y=False)
    fig.add_trace(go.Scatter(x=df[x], y=df[y2], name=name2, mode="lines+markers",
                             line=dict(color=COLORS["danger"], width=2.5)),
                  secondary_y=True)
    fig.update_layout(
        title=title, template="plotly_white",
        margin=dict(l=40, r=40, t=50, b=40),
        title_font_size=16, title_font_color=COLORS["secondary"],
        legend=dict(orientation="h", y=-0.15),
        hovermode="x unified",
    )
    return fig


# ---------------------------------------------------------------------------
# Metric computations
# ---------------------------------------------------------------------------
def compute_wow_change(series: pd.Series) -> float:
    """Week-over-week % change for the last two values."""
    if len(series) < 2:
        return 0.0
    prev, curr = series.iloc[-2], series.iloc[-1]
    if prev == 0:
        return 0.0
    return ((curr - prev) / prev) * 100


def compute_cohort_retention(users_df: pd.DataFrame, activity_df: pd.DataFrame,
                              freq="W") -> pd.DataFrame:
    """Build a cohort retention pivot table."""
    users = users_df[["user_id", "created_at"]].copy()
    users["cohort"] = pd.to_datetime(users["created_at"]).dt.to_period(freq)

    act = activity_df[["user_id", "activity_date"]].copy()
    act["activity_period"] = pd.to_datetime(act["activity_date"]).dt.to_period(freq)

    merged = act.merge(users[["user_id", "cohort"]], on="user_id")
    merged["periods_since"] = (merged["activity_period"] - merged["cohort"]).apply(lambda x: x.n)
    merged = merged[merged["periods_since"] >= 0]

    cohort_sizes = users.groupby("cohort")["user_id"].nunique()

    retention = (merged.groupby(["cohort", "periods_since"])["user_id"]
                 .nunique().reset_index())
    retention.columns = ["cohort", "periods_since", "active_users"]
    retention["cohort_size"] = retention["cohort"].map(cohort_sizes)
    retention["retention"] = retention["active_users"] / retention["cohort_size"]

    pivot = retention.pivot(index="cohort", columns="periods_since", values="retention")
    # keep last 12 cohorts and first 12 periods
    pivot = pivot.iloc[-12:, :12]
    pivot.index = [str(c) for c in pivot.index]
    pivot.columns = [f"W{int(c)}" for c in pivot.columns]
    return pivot


def compute_activation_funnel(data: dict) -> dict:
    """Compute activation funnel from sample data."""
    users = data["users"]
    onboarding = data["onboarding"]
    sessions = data["sessions"]
    tools = data["tool_usage"]
    payments = data["payments"]

    total = len(users)
    onboarded = onboarding[onboarding["is_complete"]]["user_id"].nunique()
    has_session = sessions["user_id"].nunique()
    has_tool = tools["user_id"].nunique()
    has_payment = payments["user_id"].nunique() if len(payments) > 0 else 0

    return {
        "labels": ["Signup", "Onboarding Complete", "First Session", "First Tool Use", "First Payment"],
        "values": [total, onboarded, has_session, has_tool, has_payment],
    }


def compute_token_cliff(wallets_df, activity_df):
    """Find the token balance distribution for churned vs retained users."""
    last_active = activity_df.groupby("user_id")["activity_date"].max().reset_index()
    last_active.columns = ["user_id", "last_active"]
    last_active["last_active"] = pd.to_datetime(last_active["last_active"])

    cutoff = pd.Timestamp.now() - pd.Timedelta(days=14)
    churned_ids = set(last_active[last_active["last_active"] < cutoff]["user_id"])
    retained_ids = set(last_active[last_active["last_active"] >= cutoff]["user_id"])

    w = wallets_df.copy()
    w["segment"] = w["user_id"].apply(
        lambda x: "Churned" if x in churned_ids else ("Active" if x in retained_ids else "Unknown"))
    w = w[w["segment"].isin(["Churned", "Active"])]
    return w


def compute_companion_stickiness(sessions_df, users_df, activity_df, personas_df):
    """Compute D30 retention by primary persona."""
    # Primary persona per user
    primary = (sessions_df.groupby(["user_id", "persona_id"]).size()
               .reset_index(name="count"))
    primary = primary.sort_values("count", ascending=False).drop_duplicates("user_id")

    # D30 retention per user
    users = users_df[["user_id", "created_at"]].copy()
    users["created_at"] = pd.to_datetime(users["created_at"])
    act = activity_df[["user_id", "activity_date"]].copy()
    act["activity_date"] = pd.to_datetime(act["activity_date"])

    merged = users.merge(act, on="user_id")
    merged["days_since"] = (merged["activity_date"] - merged["created_at"]).dt.days
    active_d30 = set(merged[merged["days_since"] >= 30]["user_id"].unique())

    users["retained_d30"] = users["user_id"].isin(active_d30)
    baseline = users["retained_d30"].mean()

    # Per persona
    persona_users = primary.merge(users[["user_id", "retained_d30"]], on="user_id")
    persona_ret = (persona_users.groupby("persona_id")
                   .agg(users=("user_id", "count"), retained=("retained_d30", "mean"))
                   .reset_index())
    persona_ret["stickiness_score"] = (persona_ret["retained"] / max(baseline, 0.01) * 100).round(1)
    persona_ret = persona_ret.merge(personas_df[["persona_id", "name"]], on="persona_id", how="left")
    return persona_ret.sort_values("stickiness_score", ascending=False)
