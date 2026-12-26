CREATE TABLE stg AS SELECT order_id,customer_id,store_id,status,source_system,
 lower(is_test)='true' is_test, gmv::DOUBLE gmv, discount::DOUBLE discount, delivery_fee::DOUBLE fee,
 promised_minutes::INT promised, TRY_CAST(delivered_minutes AS DOUBLE) mins,
 replace(replace(created_at,'T',' '),'Z','')::TIMESTAMP + CASE WHEN source_system='legacy_pos' THEN INTERVAL 330 MINUTE ELSE INTERVAL 0 MINUTE END ist,
 CASE WHEN lower(trim(city)) IN ('bombay','mumbai') THEN 'Mumbai' WHEN lower(trim(city)) IN ('bangalore','blr','bengaluru') THEN 'Bengaluru'
  WHEN lower(trim(city)) IN ('gurgaon','gurugram') THEN 'Gurugram' WHEN lower(trim(city)) IN ('hyd','hyderabad') THEN 'Hyderabad' END city
FROM raw;
CREATE TABLE dedup AS SELECT * FROM stg QUALIFY row_number() OVER (PARTITION BY order_id ORDER BY source_system, ist)=1;
CREATE TABLE refunds AS SELECT regexp_replace(order_id,'-R$','') order_id, -sum(gmv) refund FROM dedup WHERE status='REFUNDED' AND NOT is_test GROUP BY 1;
CREATE TABLE orders AS SELECT d.*, coalesce(r.refund,0) refund, hour(ist)<4 night, ist>=TIMESTAMP '2026-09-28' post
 FROM dedup d LEFT JOIN refunds r USING(order_id) WHERE status='DELIVERED' AND NOT is_test;
CREATE TABLE grid AS SELECT s.store_id,s.city,d::DATE night_date, count(o.order_id) n
 FROM (SELECT * FROM stores WHERE lower(night_enabled)='true') s
 CROSS JOIN generate_series(DATE '2026-09-28',DATE '2026-11-22',INTERVAL 1 DAY) t(d)
 LEFT JOIN orders o ON o.store_id=s.store_id AND o.night AND o.ist::DATE=d::DATE GROUP BY ALL;
CREATE TABLE econ AS SELECT o.*, 0.22*(gmv-discount)+fee-rider_cost_per_order::DOUBLE-7 cm_var
 FROM orders o JOIN rider r ON r.hour::INT=hour(o.ist) WHERE post;
