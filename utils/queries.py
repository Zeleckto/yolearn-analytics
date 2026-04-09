"""
SQL queries for YoLearn analytics.
Used when connected to the live Supabase PostgreSQL database.
Adjust column names based on actual schema exploration.
"""

DAILY_ACTIVE_USERS = """
SELECT DATE(activity_date) AS day,
       COUNT(DISTINCT user_id) AS dau
FROM accounts_userdailyactivity
WHERE activity_date >= :start_date
GROUP BY 1 ORDER BY 1;
"""

WEEKLY_SIGNUPS = """
SELECT DATE_TRUNC('week', created_at)::date AS week,
       COUNT(*) AS signups
FROM accounts_user
WHERE created_at >= :start_date
GROUP BY 1 ORDER BY 1;
"""

CUMULATIVE_USERS = """
SELECT DATE(created_at) AS day,
       COUNT(*) AS new_users,
       SUM(COUNT(*)) OVER (ORDER BY DATE(created_at)) AS cumulative
FROM accounts_user
GROUP BY 1 ORDER BY 1;
"""

STICKINESS = """
WITH dau AS (
    SELECT COUNT(DISTINCT user_id) AS d
    FROM accounts_userdailyactivity
    WHERE activity_date = CURRENT_DATE - 1
),
mau AS (
    SELECT COUNT(DISTINCT user_id) AS m
    FROM accounts_userdailyactivity
    WHERE activity_date >= CURRENT_DATE - 30
)
SELECT d::float / NULLIF(m, 0) AS stickiness FROM dau, mau;
"""

COHORT_RETENTION = """
WITH cohorts AS (
    SELECT id AS user_id,
           DATE_TRUNC('week', created_at)::date AS cohort_week
    FROM accounts_user
),
activity AS (
    SELECT DISTINCT user_id,
           DATE_TRUNC('week', activity_date)::date AS active_week
    FROM accounts_userdailyactivity
)
SELECT c.cohort_week,
       EXTRACT(DAYS FROM a.active_week::timestamp - c.cohort_week::timestamp)::int / 7
           AS weeks_since,
       COUNT(DISTINCT a.user_id)::float / NULLIF(COUNT(DISTINCT c.user_id), 0)
           AS retention
FROM cohorts c
LEFT JOIN activity a ON c.user_id = a.user_id
    AND a.active_week >= c.cohort_week
GROUP BY 1, 2
ORDER BY 1, 2;
"""

TOKEN_ECONOMY = """
SELECT DATE_TRUNC('week', created_at)::date AS week,
       SUM(CASE WHEN type = 'credit' THEN amount ELSE 0 END) AS tokens_in,
       SUM(CASE WHEN type = 'debit' THEN ABS(amount) ELSE 0 END) AS tokens_out,
       COUNT(DISTINCT user_id) AS transacting_users
FROM accounts_tokentransaction
WHERE created_at >= :start_date
GROUP BY 1 ORDER BY 1;
"""

ACTIVATION_FUNNEL = """
WITH signup AS (SELECT id AS user_id FROM accounts_user),
onboarded AS (
    SELECT DISTINCT user_id FROM accounts_studentonboarding
    WHERE is_complete = true
),
first_session AS (
    SELECT user_id, MIN(created_at) AS ts FROM sessions GROUP BY 1
),
first_tool AS (
    SELECT user_id, MIN(created_at) AS ts FROM student_tool_usage GROUP BY 1
),
first_pay AS (
    SELECT user_id, MIN(created_at) AS ts FROM accounts_payment GROUP BY 1
)
SELECT
    COUNT(s.user_id) AS total_signups,
    COUNT(o.user_id) AS onboarded,
    COUNT(fs.user_id) AS first_session,
    COUNT(ft.user_id) AS first_tool,
    COUNT(fp.user_id) AS first_payment
FROM signup s
LEFT JOIN onboarded o ON s.user_id = o.user_id
LEFT JOIN first_session fs ON s.user_id = fs.user_id
LEFT JOIN first_tool ft ON s.user_id = ft.user_id
LEFT JOIN first_pay fp ON s.user_id = fp.user_id;
"""

REVENUE_WEEKLY = """
SELECT DATE_TRUNC('week', created_at)::date AS week,
       SUM(amount) AS revenue,
       COUNT(DISTINCT user_id) AS paying_users
FROM accounts_payment
WHERE created_at >= :start_date
GROUP BY 1 ORDER BY 1;
"""

WALLET_DISTRIBUTION = """
SELECT balance, COUNT(*) AS users
FROM accounts_wallet
GROUP BY 1 ORDER BY 1;
"""

TOOL_USAGE_BREAKDOWN = """
SELECT tool_name, COUNT(*) AS uses, COUNT(DISTINCT user_id) AS unique_users
FROM student_tool_usage
WHERE created_at >= :start_date
GROUP BY 1 ORDER BY 2 DESC;
"""

PERSONA_POPULARITY = """
SELECT p.name AS persona_name,
       pm.session_count,
       pm.avg_rating
FROM persona_metrics pm
JOIN persona p ON pm.persona_id = p.id
ORDER BY pm.session_count DESC;
"""

SUBJECT_DEMAND = """
SELECT subject, COUNT(*) AS completions, COUNT(DISTINCT user_id) AS learners
FROM user_subtopic_progress
GROUP BY 1 ORDER BY 2 DESC;
"""

REFERRAL_FUNNEL = """
SELECT
    COUNT(DISTINCT referral_codes.code) AS codes_created,
    COUNT(DISTINCT referrals.id) AS referrals_made,
    COUNT(DISTINCT CASE WHEN referrals.converted THEN referrals.referred_user_id END)
        AS conversions
FROM referral_codes
LEFT JOIN referrals ON referral_codes.user_id = referrals.referrer_id;
"""

NOTIFICATION_EFFECTIVENESS = """
SELECT type,
       COUNT(*) AS sent,
       SUM(CASE WHEN clicked THEN 1 ELSE 0 END) AS clicked,
       SUM(CASE WHEN led_to_session THEN 1 ELSE 0 END) AS sessions_generated
FROM notification_analytics
WHERE sent_at >= :start_date
GROUP BY 1;
"""

TEACHER_EARNINGS = """
SELECT teacher_id,
       SUM(amount) AS total_earned,
       COUNT(*) AS transactions
FROM teacher_earnings_ledger
GROUP BY 1 ORDER BY 2 DESC;
"""
