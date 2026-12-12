-- Q1: Overall conversion and revenue per user by group
SELECT experiment_group, SUM(users) AS users, SUM(converters) AS converters,
       ROUND(100.0*SUM(converters)/SUM(users),2) AS cvr_pct,
       SUM(revenue_inr) AS revenue_inr,
       ROUND(1.0*SUM(revenue_inr)/SUM(users),1) AS revenue_per_user_inr
FROM experiment_daily GROUP BY experiment_group;
-- Q2: Daily sample-ratio check (variant share should stay near 50%)
SELECT date, SUM(users) AS users,
       ROUND(100.0*SUM(CASE WHEN experiment_group='variant' THEN users ELSE 0 END)/SUM(users),2) AS variant_share_pct
FROM experiment_daily GROUP BY date ORDER BY date;
-- Q3: Conversion by device and group (segment effects)
SELECT device, experiment_group, SUM(users) AS users,
       ROUND(100.0*SUM(converters)/SUM(users),2) AS cvr_pct,
       ROUND(1.0*SUM(revenue_inr)/SUM(users),1) AS revenue_per_user_inr
FROM experiment_daily GROUP BY device, experiment_group ORDER BY device, experiment_group;
-- Q4: Conversion by user type and group
SELECT user_type, experiment_group, SUM(users) AS users,
       ROUND(100.0*SUM(converters)/SUM(users),2) AS cvr_pct
FROM experiment_daily GROUP BY user_type, experiment_group ORDER BY user_type, experiment_group;
-- Q5: Guardrails — page load time and refund rate by group
SELECT experiment_group,
       ROUND(1.0*SUM(load_time_sum)/SUM(users),2) AS avg_load_sec,
       ROUND(100.0*SUM(refunds)/NULLIF(SUM(converters),0),2) AS refund_rate_pct
FROM experiment_daily GROUP BY experiment_group;
-- Q6: Daily conversion trend by group
SELECT date,
       ROUND(100.0*SUM(CASE WHEN experiment_group='control' THEN converters ELSE 0 END)/NULLIF(SUM(CASE WHEN experiment_group='control' THEN users ELSE 0 END),0),2) AS control_cvr_pct,
       ROUND(100.0*SUM(CASE WHEN experiment_group='variant' THEN converters ELSE 0 END)/NULLIF(SUM(CASE WHEN experiment_group='variant' THEN users ELSE 0 END),0),2) AS variant_cvr_pct
FROM experiment_daily GROUP BY date ORDER BY date;