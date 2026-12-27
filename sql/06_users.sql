-- Each randomised customer stays in the analysis, even with zero deliveries.
WITH baseline AS (
  SELECT customer_id,count(*) AS pre_orders,sum(gmv) AS pre_gmv
  FROM delivered WHERE study_week<=8 GROUP BY 1
), outcomes AS (
  SELECT customer_id,sum(band='Day') AS day_orders,sum(band='Night') AS nights,
    sum(CASE WHEN band='Night' THEN gmv ELSE 0 END) AS night_gmv,
    sum(CASE WHEN band='Night' THEN variable_cm ELSE 0 END) AS night_variable,
    sum(CASE WHEN band='Night' THEN cm ELSE 0 END) AS night_cm,
    sum(variable_cm) AS total_variable,
    sum(band='Night' AND week<=2) AS early,sum(band='Night' AND week>=7) AS late
  FROM priced GROUP BY 1
)
SELECT a.customer_id,a.experiment_group,c.city,
       julianday(a.assigned_at)-julianday(c.signup_date) AS tenure,
       coalesce(b.pre_orders,0) AS pre_orders,coalesce(b.pre_gmv,0) AS pre_gmv,
       coalesce(o.day_orders,0) AS day_orders,coalesce(o.nights,0) AS nights,
       coalesce(o.night_gmv,0) AS night_gmv,coalesce(o.night_variable,0) AS night_variable,
       coalesce(o.night_cm,0) AS night_cm,coalesce(o.total_variable,0) AS total_variable,
       coalesce(o.early,0) AS early,coalesce(o.late,0) AS late
FROM assignments a JOIN customers c USING(customer_id)
LEFT JOIN baseline b USING(customer_id) LEFT JOIN outcomes o USING(customer_id)
ORDER BY a.customer_id;
