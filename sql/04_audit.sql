-- Raw diagnostics overlap. Only the waterfall is additive.
SELECT 'raw' AS check_name,count(*) AS affected FROM raw
UNION ALL SELECT 'extra IDs',count(*)-count(DISTINCT order_id) FROM raw
UNION ALL SELECT 'exact extra copies',(SELECT count(*) FROM raw)-count(*) FROM (SELECT DISTINCT * FROM raw)
UNION ALL SELECT 'UTC raw',count(*) FROM staged WHERE source_system='legacy_pos'
UNION ALL SELECT 'UTC changes IST date',count(*) FROM staged WHERE date(created_at)<>date(placed_ist)
UNION ALL SELECT 'UTC changes band',count(*) FROM staged WHERE (time(created_at)<'04:00:00')<>(time(placed_ist)<'04:00:00')
UNION ALL SELECT 'UTC crosses launch',count(*) FROM staged WHERE (date(created_at)<'2026-09-28')<>(date(placed_ist)<'2026-09-28')
UNION ALL SELECT 'city relabelled',count(*) FROM staged WHERE city<>canonical_city
UNION ALL SELECT 'raw test',count(*) FROM raw WHERE is_test='True'
UNION ALL SELECT 'raw cancelled',count(*) FROM raw WHERE status='CANCELLED'
UNION ALL SELECT 'raw refund',count(*) FROM raw WHERE status='REFUNDED'
UNION ALL SELECT 'unique events',count(*) FROM events
UNION ALL SELECT 'unique test',count(*) FROM events WHERE is_test='True'
UNION ALL SELECT 'non-test cancelled',count(*) FROM events WHERE is_test='False' AND status='CANCELLED'
UNION ALL SELECT 'unique refund',count(*) FROM refunds
UNION ALL SELECT 'full refunds',count(*) FROM delivered WHERE gmv=refund
UNION ALL SELECT 'refund crosses band',count(*) FROM refunds r JOIN delivered d ON r.parent_id=d.order_id
 WHERE (time(refunded_at)<'04:00:00')<>(band='Night')
UNION ALL SELECT 'refund crosses launch',count(*) FROM refunds r JOIN delivered d ON r.parent_id=d.order_id
 WHERE (refunded_at<'2026-09-28')<>(dt<'2026-09-28')
UNION ALL SELECT 'refund after study',count(*) FROM refunds WHERE refunded_at>='2026-11-23'
UNION ALL SELECT 'clean deliveries',count(*) FROM delivered
UNION ALL SELECT 'post deliveries',count(*) FROM post
UNION ALL SELECT 'expected store nights',count(*) FROM store_nights
UNION ALL SELECT 'empty store nights',count(*) FROM store_nights WHERE n=0;
