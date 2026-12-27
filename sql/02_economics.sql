-- Anchor the end on the study window, never on the last refund timestamp.
CREATE TABLE store_nights AS
WITH RECURSIVE calendar(dt) AS (
  SELECT '2026-09-28'
  UNION ALL SELECT date(dt,'+1 day') FROM calendar WHERE dt<'2026-11-22'
), activity AS (
  SELECT store_id,dt,count(*) AS n FROM post WHERE band='Night' GROUP BY 1,2
)
SELECT s.store_id,s.city,c.dt,coalesce(a.n,0) AS n,k.nightly AS fixed_cost
FROM stores s CROSS JOIN calendar c CROSS JOIN costs k
LEFT JOIN activity a ON s.store_id=a.store_id AND c.dt=a.dt
WHERE s.night_enabled='True';
CREATE UNIQUE INDEX night_key ON store_nights(store_id,dt);

-- Per the cost sheet, refund dollars affect net GMV. See the separate
-- sensitivity analysis for a reduction in goods margin on refunded GMV.
CREATE TABLE priced AS
WITH components AS (
  SELECT p.*,k.goods_margin*(p.gmv-p.discount)+p.fee AS revenue,
         CAST(h.rider_cost_per_order AS REAL) AS rider,k.pack AS packaging,
         CASE WHEN p.band='Night' THEN sn.fixed_cost*1.0/sn.n ELSE 0.0 END AS store_share
  FROM post p CROSS JOIN costs k
  LEFT JOIN rider_rates h ON p.hr=CAST(h.hour AS INTEGER)
  LEFT JOIN store_nights sn ON p.store_id=sn.store_id AND p.dt=sn.dt
)
SELECT *,revenue-rider-packaging AS variable_cm,
       revenue-rider-packaging-store_share AS cm
FROM components;
CREATE INDEX priced_user ON priced(customer_id);

-- Complete accounting ledger. For an empty night the cost enters once,
-- with zero deliveries. It is never charged to a fictitious customer.
CREATE VIEW ledger AS
SELECT city,store_id,dt,week,band,1 AS n,gmv,refund,discount,fee,revenue,
       rider,packaging,store_share AS fixed_cost,cm FROM priced
UNION ALL
SELECT city,store_id,dt,1+CAST((julianday(dt)-julianday('2026-09-28'))/7 AS INTEGER),
       'Night',0,0,0,0,0,0,0,0,fixed_cost,-fixed_cost
FROM store_nights WHERE n=0;
