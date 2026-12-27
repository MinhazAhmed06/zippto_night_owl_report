-- SQLite. Raw CSV fields are text. The store dimension is the city reference.
-- Normalize before DISTINCT so two encodings of the same event collapse.
CREATE VIEW staged AS
SELECT r.*, s.city AS canonical_city, s.night_enabled,
       CASE WHEN r.source_system = 'legacy_pos' AND substr(r.created_at,-1)='Z'
              THEN datetime(r.created_at, '+330 minutes')
            WHEN r.source_system = 'app' AND substr(r.created_at,-1)<>'Z'
              THEN datetime(r.created_at) END AS placed_ist
FROM raw r LEFT JOIN stores s USING(store_id);

CREATE TABLE events AS
SELECT DISTINCT order_id,customer_id,store_id,rider_id,canonical_city AS city,
       night_enabled,placed_ist,status,gmv,discount,delivery_fee,promo_code,
       promised_minutes,delivered_minutes,is_test
FROM staged;
-- Stop on conflicting versions. Do not silently pick a winner.
CREATE UNIQUE INDEX event_key ON events(order_id);

CREATE VIEW refunds AS
SELECT substr(order_id,1,length(order_id)-2) AS parent_id,
       customer_id,store_id,placed_ist AS refunded_at,-CAST(gmv AS REAL) AS refund
FROM events WHERE is_test='False' AND status='REFUNDED';

-- One delivery per row. Retain fully refunded purchases. Place refunds in
-- the purchase cohort, even if the credit was issued after the study ends.
CREATE TABLE credits(parent_id TEXT PRIMARY KEY,refund REAL);
INSERT INTO credits
    SELECT parent_id, round(sum(refund),2) AS refund FROM refunds GROUP BY 1;
CREATE TABLE delivered AS
SELECT e.order_id,e.customer_id,e.store_id,e.rider_id,e.city,e.night_enabled,
       a.experiment_group,e.placed_ist,date(e.placed_ist) AS dt,
       CAST(strftime('%H',e.placed_ist) AS INTEGER) AS hr,
       CASE WHEN time(e.placed_ist)<'04:00:00' THEN 'Night' ELSE 'Day' END AS band,
       CAST((julianday(date(e.placed_ist))-julianday('2026-08-03'))/7 AS INTEGER)+1 AS study_week,
       CAST(e.gmv AS REAL) AS gmv,CAST(e.discount AS REAL) AS discount,
       CAST(e.delivery_fee AS REAL) AS fee,e.promo_code,
       coalesce(c.refund,0.0) AS refund,
       CAST(e.delivered_minutes AS REAL) <= CAST(e.promised_minutes AS REAL) AS on_time
FROM events e
LEFT JOIN credits c ON e.order_id=c.parent_id
LEFT JOIN assignments a USING(customer_id)
WHERE e.status='DELIVERED' AND e.is_test='False';
CREATE UNIQUE INDEX delivery_key ON delivered(order_id);
CREATE INDEX customer_orders ON delivered(customer_id);
CREATE VIEW post AS
SELECT *, study_week-8 AS week FROM delivered WHERE dt>='2026-09-28';
