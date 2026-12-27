-- Does the higher on-time percentage mean delivery is faster?
SELECT band,CAST(promised_minutes AS INTEGER) AS promise,count(*) AS orders,
       round(100*avg(on_time),2) AS on_time_pct,
       round(avg(delivered_minutes),2) AS mean_minutes,
       round(100*avg(CAST(delivered_minutes AS REAL)<=10),2) AS within_ten_pct
FROM priced JOIN events USING(order_id)
GROUP BY 1,2 ORDER BY band DESC;
