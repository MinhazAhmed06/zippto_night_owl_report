WITH totals AS (
 SELECT city,band,sum(n) orders,sum(gmv) gross,sum(refund) refunds,
        sum(discount) discounts,sum(fee) fees,sum(revenue) revenue,
        sum(rider) rider,sum(packaging) packaging,sum(fixed_cost) fixed,sum(cm) cm
 FROM ledger GROUP BY city,band
 UNION ALL
 SELECT 'All',band,sum(n),sum(gmv),sum(refund),sum(discount),sum(fee),
        sum(revenue),sum(rider),sum(packaging),sum(fixed_cost),sum(cm)
 FROM ledger GROUP BY band
)
SELECT city,band,orders,round(gross,2) gmv,round(refunds,2) refunds,
       round(discounts,2) discounts,round(fees,2) fees,round(revenue,2) revenue,
       rider,packaging,round(fixed,2) store,round(cm,2) contribution,
       round((cm+fixed)/orders,2) variable_per_order,
       round(fixed/orders,2) store_per_order,round(cm/orders,2) cm_per_order,
       round((cm-goods_margin*refunds)/orders,2) cm_if_goods_margin_reversed,
       CASE WHEN band='Night' THEN round(orders*nightly/fixed,2) END orders_per_store_night,
       CASE WHEN band='Night' THEN round(nightly*orders/(cm+fixed),2) END break_even_volume
FROM totals CROSS JOIN costs ORDER BY band DESC,city;
