-- Q01 | Delivered orders after cleaning, full 16 weeks
SELECT count(*) AS delivered_orders FROM delivered;

-- Q02 | Net GMV by city since launch, INR
SELECT rank() OVER (ORDER BY round(sum(gmv-refund),2) DESC) AS city_rank,
       city,round(sum(gmv-refund),2) AS net_gmv
FROM post GROUP BY city ORDER BY city_rank;

-- Q03 | Night share since launch
SELECT sum(band='Night') AS night_orders,count(*) AS orders,
       round(100.0*sum(band='Night')/count(*),4) AS night_pct FROM post;

-- Q04 | Gross AOV since launch, INR
SELECT band,round(avg(gmv),2) AS aov FROM post GROUP BY band ORDER BY band DESC;

-- Q05 | On-time rate since launch, inclusive of the promised minute
SELECT band,sum(on_time) AS on_time,count(*) AS orders,round(100*avg(on_time),4) AS on_time_pct
FROM post GROUP BY band ORDER BY band DESC;

-- Q06 | Contribution per order since launch, INR including all store-nights
SELECT band,round(sum(cm)/sum(n),2) AS cm_per_order
FROM ledger GROUP BY band ORDER BY band DESC;

-- Q07 | Lowest contribution per night order since launch, INR
SELECT city,round(sum(cm)/sum(n),2) AS cm_per_order
FROM ledger WHERE band='Night' GROUP BY city ORDER BY sum(cm)/sum(n) LIMIT 1;

-- Q08 | Repeat among post-launch night buyers
WITH buyers AS (
  SELECT customer_id,count(*) AS n FROM post WHERE band='Night' GROUP BY customer_id
)
SELECT sum(n>=2) AS repeaters,count(*) AS buyers,
       round(100.0*sum(n>=2)/count(*),4) AS repeat_pct FROM buyers;

-- Q09 | Refunded value as a share of gross GMV since launch
SELECT band,round(sum(refund),2) AS refunded,round(sum(gmv),2) AS gmv,
       round(100.0*sum(refund)/sum(gmv),4) AS refund_pct
FROM post GROUP BY band ORDER BY band DESC;

-- Q10 | Duplicate event rows removed before test and status filters
SELECT count(*)-count(DISTINCT order_id) AS duplicates FROM raw;

-- Q11 | UTC rows in the untouched input
SELECT count(*) AS utc_rows FROM raw WHERE substr(created_at,-1)='Z';

-- Q12 | Night orders per assigned customer and relative lift since launch
WITH rates AS (
  SELECT a.experiment_group,count(p.order_id)*1.0/count(DISTINCT a.customer_id) AS rate
  FROM assignments a LEFT JOIN post p
    ON a.customer_id=p.customer_id AND p.band='Night'
  GROUP BY a.experiment_group
), arms AS (
  SELECT max(CASE WHEN experiment_group='free_delivery' THEN rate END) AS treatment,
         max(CASE WHEN experiment_group='control' THEN rate END) AS control
  FROM rates
)
SELECT round(treatment,6) AS free_delivery,round(control,6) AS control,
       round(100*(treatment/control-1),4) AS lift_pct FROM arms;
