"""
Database connection manager for Supabase PostgreSQL.
Falls back to generated sample data if DB is unavailable.
"""

import os
import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# Connection
# ---------------------------------------------------------------------------

def get_engine():
    """Create SQLAlchemy engine from env vars."""
    url = os.getenv("DATABASE_URL")
    if not url:
        host = os.getenv("SUPABASE_DB_HOST", "")
        port = os.getenv("SUPABASE_DB_PORT", "5432")
        name = os.getenv("SUPABASE_DB_NAME", "postgres")
        user = os.getenv("SUPABASE_DB_USER", "postgres")
        pwd  = os.getenv("SUPABASE_DB_PASSWORD", "")
        if host and pwd:
            url = f"postgresql://{user}:{pwd}@{host}:{port}/{name}"
    if not url:
        return None
    try:
        engine = create_engine(url, pool_pre_ping=True, pool_size=5,
                               connect_args={"connect_timeout": 10})
        # test
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return engine
    except Exception as e:
        st.sidebar.warning(f"DB connection failed: {e}")
        return None


@st.cache_resource(ttl=300)
def _cached_engine():
    return get_engine()


def run_query(query: str, params: dict | None = None) -> pd.DataFrame:
    """Run SQL and return DataFrame. Returns empty DF on failure."""
    engine = _cached_engine()
    if engine is None:
        return pd.DataFrame()
    try:
        with engine.connect() as conn:
            return pd.read_sql(text(query), conn, params=params or {})
    except Exception as e:
        st.error(f"Query error: {e}")
        return pd.DataFrame()


def is_connected() -> bool:
    return _cached_engine() is not None


# ---------------------------------------------------------------------------
# Sample data generator (used when DB is not connected)
# ---------------------------------------------------------------------------

_RNG = np.random.default_rng(42)
_TODAY = datetime.now().date()
_START = _TODAY - timedelta(days=180)


def _date_range(start=_START, end=_TODAY):
    return pd.date_range(start, end, freq="D")


def sample_users(n=2500):
    dates = pd.to_datetime(_RNG.choice(_date_range(), size=n, replace=True))
    return pd.DataFrame({
        "user_id": range(1, n + 1),
        "created_at": sorted(dates),
        "is_student": _RNG.choice([True, False], size=n, p=[0.85, 0.15]),
    })


def sample_daily_activity(users_df: pd.DataFrame):
    rows = []
    for _, u in users_df.iterrows():
        signup = u["created_at"]
        # user is active some random days after signup
        n_active = _RNG.integers(1, 90)
        possible = pd.date_range(signup, _TODAY, freq="D")
        if len(possible) == 0:
            continue
        active_days = _RNG.choice(possible, size=min(n_active, len(possible)), replace=False)
        for d in active_days:
            rows.append({"user_id": u["user_id"], "activity_date": d})
    return pd.DataFrame(rows)


def sample_sessions(activity_df: pd.DataFrame):
    rows = []
    sid = 1
    for _, a in activity_df.iterrows():
        n_sessions = _RNG.integers(1, 4)
        for _ in range(n_sessions):
            dur = int(_RNG.exponential(12) + 1)
            msgs = int(_RNG.exponential(6) + 1)
            rows.append({
                "session_id": sid,
                "user_id": a["user_id"],
                "created_at": a["activity_date"],
                "duration_minutes": dur,
                "message_count": msgs,
                "persona_id": int(_RNG.integers(1, 16)),
            })
            sid += 1
    return pd.DataFrame(rows)


def sample_token_transactions(users_df: pd.DataFrame):
    rows = []
    for _, u in users_df.iterrows():
        signup = u["created_at"]
        # initial free credit
        rows.append({
            "user_id": u["user_id"],
            "type": "credit",
            "amount": 50,
            "created_at": signup,
            "source": "signup_bonus",
        })
        # random debits
        n_debits = _RNG.integers(0, 40)
        days_active = (pd.Timestamp(_TODAY) - signup).days
        if days_active <= 0:
            continue
        for _ in range(n_debits):
            dt = signup + timedelta(days=int(_RNG.integers(0, max(days_active, 1))))
            amt = int(_RNG.choice([1, 2, 3, 5, 10], p=[0.3, 0.25, 0.2, 0.15, 0.1]))
            rows.append({
                "user_id": u["user_id"],
                "type": "debit",
                "amount": amt,
                "created_at": dt,
                "source": _RNG.choice(["chat", "flashcard", "podcast", "live_audio", "live_video"]),
            })
        # some users recharge
        if _RNG.random() < 0.18:
            n_rech = _RNG.integers(1, 4)
            for _ in range(n_rech):
                dt = signup + timedelta(days=int(_RNG.integers(3, max(days_active, 4))))
                amt = int(_RNG.choice([50, 100, 200, 500], p=[0.4, 0.3, 0.2, 0.1]))
                rows.append({
                    "user_id": u["user_id"],
                    "type": "credit",
                    "amount": amt,
                    "created_at": dt,
                    "source": "recharge",
                })
    return pd.DataFrame(rows)


def sample_payments(token_df: pd.DataFrame):
    recharges = token_df[token_df["source"] == "recharge"].copy()
    if recharges.empty:
        return pd.DataFrame(columns=["user_id", "amount", "created_at"])
    recharges = recharges.rename(columns={"amount": "amount"})[["user_id", "amount", "created_at"]]
    # price per token ~₹2
    recharges["amount"] = recharges["amount"] * 2
    return recharges.reset_index(drop=True)


def sample_tool_usage(sessions_df: pd.DataFrame):
    tools = ["flashcard", "podcast_gen", "live_audio", "live_video", "sketchpad", "content_lab"]
    rows = []
    for _, s in sessions_df.iterrows():
        if _RNG.random() < 0.35:
            t = _RNG.choice(tools, p=[0.3, 0.15, 0.2, 0.1, 0.15, 0.1])
            rows.append({
                "user_id": s["user_id"],
                "session_id": s["session_id"],
                "tool_name": t,
                "created_at": s["created_at"],
                "tokens_spent": int(_RNG.integers(1, 6)),
            })
    return pd.DataFrame(rows)


def sample_subtopic_progress(users_df: pd.DataFrame):
    subjects = ["Physics", "Chemistry", "Biology", "Mathematics"]
    rows = []
    for _, u in users_df.iterrows():
        n = _RNG.integers(0, 20)
        signup = u["created_at"]
        days_active = max((pd.Timestamp(_TODAY) - signup).days, 1)
        for i in range(n):
            rows.append({
                "user_id": u["user_id"],
                "subject": _RNG.choice(subjects),
                "subtopic_id": int(_RNG.integers(1, 200)),
                "completed_at": signup + timedelta(days=int(_RNG.integers(0, days_active))),
                "score": round(float(_RNG.uniform(0.3, 1.0)), 2),
            })
    return pd.DataFrame(rows)


def sample_referrals(users_df: pd.DataFrame):
    rows = []
    user_ids = users_df["user_id"].tolist()
    for uid in user_ids:
        if _RNG.random() < 0.12:
            n = _RNG.integers(1, 5)
            referred = _RNG.choice(user_ids, size=min(n, len(user_ids)), replace=False)
            for r in referred:
                if r != uid:
                    rows.append({"referrer_id": uid, "referred_user_id": int(r),
                                 "converted": bool(_RNG.random() < 0.4)})
    return pd.DataFrame(rows)


def sample_personas():
    names = ["Aria", "Sage", "Nova", "Echo", "Zen", "Luna", "Atlas",
             "Pixel", "Cosmo", "Bloom", "Spark", "Drift", "Ivy", "Rex", "Willow"]
    return pd.DataFrame({
        "persona_id": range(1, len(names) + 1),
        "name": names,
        "category": _RNG.choice(["Tutor", "Coach", "Buddy"], size=len(names)),
    })


def sample_onboarding(users_df: pd.DataFrame):
    return pd.DataFrame({
        "user_id": users_df["user_id"],
        "is_complete": _RNG.random(len(users_df)) < 0.62,
    })


def sample_notifications(users_df: pd.DataFrame):
    rows = []
    for _, u in users_df.iterrows():
        n = _RNG.integers(0, 30)
        signup = u["created_at"]
        days_active = max((pd.Timestamp(_TODAY) - signup).days, 1)
        for _ in range(n):
            sent = signup + timedelta(days=int(_RNG.integers(0, days_active)))
            rows.append({
                "user_id": u["user_id"],
                "sent_at": sent,
                "type": _RNG.choice(["learning_reminder", "streak", "promo", "social"]),
                "clicked": bool(_RNG.random() < 0.12),
                "led_to_session": bool(_RNG.random() < 0.06),
            })
    return pd.DataFrame(rows)


def sample_test_reports(users_df: pd.DataFrame):
    rows = []
    for _, u in users_df.iterrows():
        n = _RNG.integers(0, 8)
        signup = u["created_at"]
        days_active = max((pd.Timestamp(_TODAY) - signup).days, 1)
        for i in range(n):
            rows.append({
                "user_id": u["user_id"],
                "test_date": signup + timedelta(days=int(_RNG.integers(0, days_active))),
                "subject": _RNG.choice(["Physics", "Chemistry", "Biology", "Mathematics"]),
                "score": round(float(_RNG.uniform(20, 100)), 1),
                "max_score": 100,
            })
    return pd.DataFrame(rows)


def sample_wallets(users_df, token_df):
    balances = token_df.copy()
    balances["signed"] = balances.apply(
        lambda r: r["amount"] if r["type"] == "credit" else -r["amount"], axis=1)
    bal = balances.groupby("user_id")["signed"].sum().reset_index()
    bal.columns = ["user_id", "balance"]
    bal["balance"] = bal["balance"].clip(lower=0)
    # merge in users with no transactions
    result = users_df[["user_id"]].merge(bal, on="user_id", how="left")
    result["balance"] = result["balance"].fillna(50)  # signup bonus
    return result


def sample_teacher_earnings():
    rows = []
    for tid in range(1, 16):
        n = _RNG.integers(5, 50)
        for _ in range(n):
            rows.append({
                "teacher_id": tid,
                "amount": round(float(_RNG.uniform(10, 500)), 2),
                "date": _START + timedelta(days=int(_RNG.integers(0, 180))),
                "type": _RNG.choice(["session_earning", "bonus"]),
            })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Cached sample data loader
# ---------------------------------------------------------------------------

@st.cache_data(ttl=600)
def load_sample_data():
    users = sample_users()
    activity = sample_daily_activity(users)
    sessions = sample_sessions(activity)
    tokens = sample_token_transactions(users)
    payments = sample_payments(tokens)
    tools = sample_tool_usage(sessions)
    progress = sample_subtopic_progress(users)
    referrals = sample_referrals(users)
    personas = sample_personas()
    onboarding = sample_onboarding(users)
    notifications = sample_notifications(users)
    tests = sample_test_reports(users)
    wallets = sample_wallets(users, tokens)
    teacher_earnings = sample_teacher_earnings()

    return {
        "users": users,
        "daily_activity": activity,
        "sessions": sessions,
        "token_transactions": tokens,
        "payments": payments,
        "tool_usage": tools,
        "subtopic_progress": progress,
        "referrals": referrals,
        "personas": personas,
        "onboarding": onboarding,
        "notifications": notifications,
        "test_reports": tests,
        "wallets": wallets,
        "teacher_earnings": teacher_earnings,
    }
