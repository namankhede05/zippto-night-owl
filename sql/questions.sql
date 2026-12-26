-- Q1 | Delivered orders after cleaning | Dedup on order_id after normalising; drop tests.
SELECT count(*) FROM orders;
-- Q2 | Net GMV (INR) by city since launch, ranked | Refunds assigned to the original order.
SELECT city, sum(gmv-refund) v FROM econ GROUP BY 1 ORDER BY v DESC;
-- Q3 | Night share of orders (%) | Delivered orders since launch.
SELECT 100*avg(night::INT) FROM econ;
-- Q4 | AOV day, night (INR) | Mean GMV.
SELECT night, avg(gmv) FROM econ GROUP BY 1 ORDER BY 1;
-- Q5 | On-time % day, night | delivered_minutes <= promised_minutes.
SELECT night, 100*avg((mins<=promised)::INT) FROM econ GROUP BY 1 ORDER BY 1;
-- Q6 | Contribution margin per order day, night (INR) | Night includes INR 2,300 per store-night (16 x 56).
SELECT night, (sum(cm_var)-CASE WHEN night THEN 2300*(SELECT count(*) FROM grid) ELSE 0 END)/count(*) FROM econ GROUP BY night ORDER BY 1;
-- Q7 | Night margin per order by city, worst first (INR) | Store cost by city from the store-night grid.
SELECT e.city,(sum(cm_var)-any_value(g.cost))/count(*) v FROM econ e JOIN (SELECT city,2300*count(*) cost FROM grid GROUP BY 1) g USING(city) WHERE night GROUP BY 1 ORDER BY v;
-- Q8 | Night repeat rate (%) | Customers with 2+ night orders / 1+.
SELECT 100*avg((n>=2)::INT) FROM (SELECT customer_id,count(*) n FROM econ WHERE night GROUP BY 1);
-- Q9 | Refund rate % day, night | Refunded GMV / GMV.
SELECT night, 100*sum(refund)/sum(gmv) FROM econ GROUP BY 1 ORDER BY 1;
-- Q10 | Duplicate rows removed | Raw rows minus distinct order_id.
SELECT (SELECT count(*) FROM stg)-(SELECT count(*) FROM dedup);
-- Q11 | Raw rows stamped in UTC | source_system = legacy_pos (Z suffix).
SELECT count(*) FROM raw WHERE source_system='legacy_pos';
-- Q12 | Night orders per assigned user: control, free delivery; lift % | All assigned users, zeros included.
WITH u AS (SELECT a.experiment_group g, a.customer_id, count(e.order_id) n FROM assign a LEFT JOIN econ e ON e.customer_id=a.customer_id AND e.night GROUP BY ALL),
m AS (SELECT avg(n) FILTER (g='control') c, avg(n) FILTER (g='free_delivery') f FROM u) SELECT c,f,100*(f/c-1) FROM m;
