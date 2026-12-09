-- =============================================================================
-- Healthcare Lead Conversion - SQL analysis layer
-- Table: leads  (import data/leads.csv)   Table: channel_spend (data/channel_spend.csv)
-- Written in portable ANSI-style SQL; tested on SQLite. For SQL Server / MySQL /
-- PostgreSQL only the date functions (strftime) need swapping, see notes inline.
-- =============================================================================

-- 1) Overall funnel by phase (baseline vs optimised) ---------------------------
SELECT
    phase,
    COUNT(*)                                             AS leads,
    SUM(contacted)                                       AS contacted,
    SUM(appointment_booked)                              AS booked,
    SUM(appointment_attended)                            AS attended,
    SUM(converted)                                       AS converted,
    ROUND(100.0 * SUM(contacted) / COUNT(*), 1)          AS contact_rate_pct,
    ROUND(100.0 * SUM(appointment_booked) / NULLIF(SUM(contacted), 0), 1)           AS booking_rate_pct,
    ROUND(100.0 * SUM(appointment_attended) / NULLIF(SUM(appointment_booked), 0), 1) AS show_rate_pct,
    ROUND(100.0 * SUM(converted) / NULLIF(SUM(appointment_attended), 0), 1)          AS close_rate_pct,
    ROUND(100.0 * SUM(converted) / COUNT(*), 2)          AS lead_to_conversion_pct,
    SUM(revenue_inr)                                     AS revenue_inr
FROM leads
GROUP BY phase
ORDER BY phase;

-- 2) Channel scorecard with unit economics -------------------------------------
WITH spend AS (
    SELECT channel, SUM(marketing_spend_inr) AS spend_inr
    FROM channel_spend
    GROUP BY channel
),
perf AS (
    SELECT
        channel,
        COUNT(*)       AS leads,
        SUM(converted) AS converted,
        SUM(revenue_inr) AS revenue_inr
    FROM leads
    GROUP BY channel
)
SELECT
    p.channel,
    p.leads,
    p.converted,
    ROUND(100.0 * p.converted / p.leads, 1)                       AS conversion_pct,
    s.spend_inr,
    ROUND(1.0 * s.spend_inr / p.leads, 0)                         AS cost_per_lead,
    ROUND(1.0 * s.spend_inr / NULLIF(p.converted, 0), 0)          AS cost_per_conversion,
    ROUND(1.0 * p.revenue_inr / NULLIF(s.spend_inr, 0), 1)        AS revenue_per_rupee_spent
FROM perf p
JOIN spend s ON s.channel = p.channel
ORDER BY conversion_pct DESC;

-- 3) Speed-to-lead: contact and conversion by response-time bucket -------------
SELECT
    CASE
        WHEN first_response_minutes <  5   THEN '1) <5 min'
        WHEN first_response_minutes < 15   THEN '2) 5-15 min'
        WHEN first_response_minutes < 30   THEN '3) 15-30 min'
        WHEN first_response_minutes < 60   THEN '4) 30-60 min'
        WHEN first_response_minutes < 180  THEN '5) 1-3 h'
        WHEN first_response_minutes < 480  THEN '6) 3-8 h'
        WHEN first_response_minutes < 1440 THEN '7) 8-24 h'
        ELSE '8) >24 h'
    END                                                   AS response_bucket,
    COUNT(*)                                              AS leads,
    ROUND(100.0 * AVG(contacted), 1)                      AS contact_rate_pct,
    ROUND(100.0 * AVG(converted), 1)                      AS conversion_pct
FROM leads
GROUP BY 1
ORDER BY 1;

-- 4) Where do we lose leads? Final stage reached, by phase ---------------------
SELECT
    phase,
    final_stage,
    COUNT(*) AS leads,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY phase), 1) AS pct_of_phase
FROM leads
GROUP BY phase, final_stage
ORDER BY phase, leads DESC;

-- 5) Monthly trend (SQLite strftime; SQL Server: FORMAT(created_at,'yyyy-MM'),
--    PostgreSQL: TO_CHAR(created_at,'YYYY-MM')) ---------------------------------
SELECT
    strftime('%Y-%m', created_at)                         AS month,
    COUNT(*)                                              AS leads,
    SUM(converted)                                        AS converted,
    ROUND(100.0 * AVG(converted), 2)                      AS conversion_pct,
    ROUND(AVG(first_response_minutes), 0)                 AS avg_response_min
FROM leads
GROUP BY 1
ORDER BY 1;

-- 6) Appointment reminders: effect on show rate ---------------------------------
SELECT
    reminder_sent,
    COUNT(*)                                              AS booked_appointments,
    ROUND(100.0 * AVG(appointment_attended), 1)           AS show_rate_pct
FROM leads
WHERE appointment_booked = 1
GROUP BY reminder_sent;

-- 7) Agent leaderboard with gap vs team average ---------------------------------
WITH team AS (SELECT AVG(converted) AS team_avg FROM leads)
SELECT
    l.agent_id,
    COUNT(*)                                              AS leads,
    SUM(l.converted)                                      AS converted,
    ROUND(100.0 * AVG(l.converted), 1)                    AS conversion_pct,
    ROUND(100.0 * (AVG(l.converted) - t.team_avg), 1)     AS gap_vs_team_pp,
    ROUND(AVG(l.first_response_minutes), 0)               AS avg_response_min
FROM leads l CROSS JOIN team t
GROUP BY l.agent_id, t.team_avg
ORDER BY conversion_pct DESC;

-- 8) Revenue concentration: service line x channel (top combinations) ------------
SELECT
    service_line,
    channel,
    COUNT(*)                                              AS leads,
    SUM(converted)                                        AS converted,
    SUM(revenue_inr)                                      AS revenue_inr,
    ROUND(1.0 * SUM(revenue_inr) / COUNT(*), 0)           AS revenue_per_lead
FROM leads
GROUP BY service_line, channel
HAVING COUNT(*) >= 50
ORDER BY revenue_per_lead DESC
LIMIT 10;

-- 9) Stale leads: contacted but no booking, no activity for 7+ days ---------------
--    (the "re-engagement list" operations can work every Monday)
SELECT lead_id, channel, service_line, branch, agent_id, first_contact_at
FROM leads
WHERE contacted = 1
  AND appointment_booked = 0
  AND first_contact_at <= date((SELECT MAX(created_at) FROM leads), '-7 day')
ORDER BY first_contact_at DESC
LIMIT 100;
