-- ============================================================
-- YoLearn.ai Analytics — SQL Views
-- Run these against Supabase PostgreSQL to create reusable views
-- Adjust column/table names based on actual schema exploration
-- ============================================================

-- 1. Daily Active Users
CREATE OR REPLACE VIEW v_dau AS
SELECT DATE(activity_date) AS day,
       COUNT(DISTINCT user_id) AS dau
FROM accounts_userdailyactivity
GROUP BY 1;

-- 2. Weekly Signups
CREATE OR REPLACE VIEW v_weekly_signups AS
SELECT DATE_TRUNC('week', created_at)::date AS week,
       COUNT(*) AS signups
FROM accounts_user
GROUP BY 1;

-- 3. DAU/MAU Stickiness
CREATE OR REPLACE VIEW v_stickiness AS
WITH dau AS (
    SELECT COUNT(DISTINCT user_id) AS daily_users
    FROM accounts_userdailyactivity
    WHERE activity_date = CURRENT_DATE - 1
),
mau AS (
    SELECT COUNT(DISTINCT user_id) AS monthly_users
    FROM accounts_userdailyactivity
    WHERE activity_date >= CURRENT_DATE - 30
)
SELECT daily_users::float / NULLIF(monthly_users, 0) AS stickiness
FROM dau, mau;

-- 4. Cohort Retention
CREATE OR REPLACE VIEW v_cohort_retention AS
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
           AS weeks_since_signup,
       COUNT(DISTINCT a.user_id)::float /
           NULLIF(COUNT(DISTINCT c.user_id), 0) AS retention_rate
FROM cohorts c
LEFT JOIN activity a ON c.user_id = a.user_id
    AND a.active_week >= c.cohort_week
GROUP BY 1, 2;

-- 5. Token Economy Weekly
CREATE OR REPLACE VIEW v_token_economy_weekly AS
SELECT DATE_TRUNC('week', created_at)::date AS week,
       SUM(CASE WHEN type = 'credit' THEN amount ELSE 0 END) AS tokens_in,
       SUM(CASE WHEN type = 'debit' THEN ABS(amount) ELSE 0 END) AS tokens_out,
       COUNT(DISTINCT user_id) AS transacting_users,
       SUM(CASE WHEN type = 'debit' THEN ABS(amount) ELSE 0 END)::float /
           NULLIF(SUM(CASE WHEN type = 'credit' THEN amount ELSE 0 END), 0) AS sell_through
FROM accounts_tokentransaction
GROUP BY 1;

-- 6. Activation Funnel
CREATE OR REPLACE VIEW v_activation_funnel AS
WITH signup AS (SELECT id AS user_id FROM accounts_user),
onboarded AS (
    SELECT DISTINCT user_id FROM accounts_studentonboarding WHERE is_complete = true
),
first_session AS (SELECT user_id FROM sessions GROUP BY 1),
first_tool AS (SELECT user_id FROM student_tool_usage GROUP BY 1),
first_pay AS (SELECT user_id FROM accounts_payment GROUP BY 1)
SELECT
    COUNT(s.user_id) AS signups,
    COUNT(o.user_id) AS onboarded,
    COUNT(fs.user_id) AS first_session,
    COUNT(ft.user_id) AS first_tool,
    COUNT(fp.user_id) AS first_payment
FROM signup s
LEFT JOIN onboarded o ON s.user_id = o.user_id
LEFT JOIN first_session fs ON s.user_id = fs.user_id
LEFT JOIN first_tool ft ON s.user_id = ft.user_id
LEFT JOIN first_pay fp ON s.user_id = fp.user_id;

-- 7. Revenue Weekly
CREATE OR REPLACE VIEW v_revenue_weekly AS
SELECT DATE_TRUNC('week', created_at)::date AS week,
       SUM(amount) AS revenue,
       COUNT(DISTINCT user_id) AS paying_users,
       SUM(amount)::float / NULLIF(COUNT(DISTINCT user_id), 0) AS arppu
FROM accounts_payment
GROUP BY 1;

-- 8. Tool Usage Breakdown
CREATE OR REPLACE VIEW v_tool_usage AS
SELECT tool_name,
       COUNT(*) AS total_uses,
       COUNT(DISTINCT user_id) AS unique_users,
       SUM(tokens_spent) AS total_tokens
FROM student_tool_usage
GROUP BY 1;

-- 9. Token Cliff Analysis
CREATE OR REPLACE VIEW v_token_cliff AS
WITH last_activity AS (
    SELECT user_id, MAX(activity_date) AS last_active
    FROM accounts_userdailyactivity GROUP BY 1
),
segments AS (
    SELECT user_id,
           CASE WHEN last_active < CURRENT_DATE - 14 THEN 'churned' ELSE 'active' END AS segment
    FROM last_activity
)
SELECT s.segment, w.balance, COUNT(*) AS users
FROM accounts_wallet w
JOIN segments s ON w.user_id = s.user_id
GROUP BY 1, 2;

-- 10. Companion Stickiness
CREATE OR REPLACE VIEW v_companion_stickiness AS
WITH user_primary_persona AS (
    SELECT user_id, persona_id,
           ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY COUNT(*) DESC) AS rn
    FROM sessions
    GROUP BY 1, 2
),
user_retention AS (
    SELECT u.id AS user_id,
           EXISTS (
               SELECT 1 FROM accounts_userdailyactivity a
               WHERE a.user_id = u.id
               AND a.activity_date >= u.created_at + INTERVAL '30 days'
           ) AS retained_d30
    FROM accounts_user u
)
SELECT up.persona_id,
       COUNT(*) AS users,
       AVG(CASE WHEN ur.retained_d30 THEN 1.0 ELSE 0.0 END) AS d30_retention
FROM user_primary_persona up
JOIN user_retention ur ON up.user_id = ur.user_id
WHERE up.rn = 1
GROUP BY 1;

-- 11. Referral Network Depth (recursive)
CREATE OR REPLACE VIEW v_referral_depth AS
WITH RECURSIVE chain AS (
    SELECT referred_user_id AS user_id, referrer_id, 1 AS depth, referrer_id AS root
    FROM referrals
    UNION ALL
    SELECT r.referred_user_id, r.referrer_id, c.depth + 1, c.root
    FROM referrals r JOIN chain c ON r.referrer_id = c.user_id
    WHERE c.depth < 10
)
SELECT root, MAX(depth) AS max_chain_depth, COUNT(*) AS total_referrals
FROM chain GROUP BY 1;

-- 12. Notification Fatigue
CREATE OR REPLACE VIEW v_notification_fatigue AS
WITH user_notifs AS (
    SELECT user_id, COUNT(*) AS notifications_received,
           SUM(CASE WHEN clicked THEN 1 ELSE 0 END) AS clicked
    FROM notification_analytics GROUP BY 1
),
user_sessions AS (
    SELECT user_id, COUNT(*) AS sessions FROM sessions GROUP BY 1
)
SELECT
    CASE
        WHEN n.notifications_received <= 5 THEN '1-5'
        WHEN n.notifications_received <= 10 THEN '6-10'
        WHEN n.notifications_received <= 15 THEN '11-15'
        WHEN n.notifications_received <= 20 THEN '16-20'
        ELSE '20+'
    END AS notif_bucket,
    AVG(s.sessions) AS avg_sessions,
    AVG(n.clicked::float / NULLIF(n.notifications_received, 0)) AS avg_ctr
FROM user_notifs n
LEFT JOIN user_sessions s ON n.user_id = s.user_id
GROUP BY 1;

-- 13. Subject Demand
CREATE OR REPLACE VIEW v_subject_demand AS
SELECT subject,
       COUNT(*) AS completions,
       COUNT(DISTINCT user_id) AS learners,
       AVG(score) AS avg_score
FROM user_subtopic_progress
GROUP BY 1;

-- 14. Teacher Marketplace Health
CREATE OR REPLACE VIEW v_teacher_health AS
SELECT teacher_id,
       SUM(amount) AS total_earned,
       COUNT(*) AS transactions,
       MIN(date) AS first_earning,
       MAX(date) AS last_earning
FROM teacher_earnings_ledger
GROUP BY 1;
