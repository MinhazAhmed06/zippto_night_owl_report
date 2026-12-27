-- Break-even savings for closing two hours earlier, with no substitution.
-- All monetary figures in INR, using the current fee mix.
WITH summary AS (
  SELECT city, count(*) AS orders, sum(hr<2) AS early,
         sum(CASE WHEN hr>=2 THEN variable_cm ELSE 0 END) AS forgone
  FROM priced WHERE band='Night' GROUP BY 1
), footprint AS (
  SELECT city,count(*) AS store_nights FROM store_nights GROUP BY city
)
SELECT city,orders,early,orders-early AS late,round(100.0*early/orders,2) AS early_pct,
       round(forgone,2) AS lost_variable_cm,round(forgone/store_nights,2) AS savings_needed
FROM summary JOIN footprint USING(city) ORDER BY city;
