# The 12 business answers

## Q1. Delivered orders after cleaning
**Result:** 316,981
**Method:** Dedup on order_id after normalising; drop tests.
```sql
SELECT count(*) FROM orders;
```

## Q2. Net GMV (INR) by city since launch, ranked
**Result:** Bengaluru 32,123,771.74; Mumbai 29,164,027.49; Gurugram 17,017,372.66; Hyderabad 16,815,852.52
**Method:** Refunds assigned to the original order.
```sql
SELECT city, sum(gmv-refund) v FROM econ GROUP BY 1 ORDER BY v DESC;
```

## Q3. Night share of orders (%)
**Result:** 16.89
**Method:** Delivered orders since launch.
```sql
SELECT 100*avg(night::INT) FROM econ;
```

## Q4. AOV day, night (INR)
**Result:** Day 575.30; Night 475.08
**Method:** Mean GMV.
```sql
SELECT night, avg(gmv) FROM econ GROUP BY 1 ORDER BY 1;
```

## Q5. On-time % day, night
**Result:** Day 66.58; Night 80.31
**Method:** delivered_minutes <= promised_minutes.
```sql
SELECT night, 100*avg((mins<=promised)::INT) FROM econ GROUP BY 1 ORDER BY 1;
```

## Q6. Contribution margin per order day, night (INR)
**Result:** Day 97.17; Night -21.52
**Method:** Night includes INR 2,300 per store-night (16 x 56).
```sql
SELECT night, (sum(cm_var)-CASE WHEN night THEN 2300*(SELECT count(*) FROM grid) ELSE 0 END)/count(*) FROM econ GROUP BY night ORDER BY 1;
```

## Q7. Night margin per order by city, worst first (INR)
**Result:** Hyderabad -52.14; Gurugram -50.65; Mumbai -9.41; Bengaluru -1.77
**Method:** Store cost by city from the store-night grid.
```sql
SELECT e.city,(sum(cm_var)-any_value(g.cost))/count(*) v FROM econ e JOIN (SELECT city,2300*count(*) cost FROM grid GROUP BY 1) g USING(city) WHERE night GROUP BY 1 ORDER BY v;
```

## Q8. Night repeat rate (%)
**Result:** 85.72
**Method:** Customers with 2+ night orders / 1+.
```sql
SELECT 100*avg((n>=2)::INT) FROM (SELECT customer_id,count(*) n FROM econ WHERE night GROUP BY 1);
```

## Q9. Refund rate % day, night
**Result:** Day 1.81; Night 2.72
**Method:** Refunded GMV / GMV.
```sql
SELECT night, 100*sum(refund)/sum(gmv) FROM econ GROUP BY 1 ORDER BY 1;
```

## Q10. Duplicate rows removed
**Result:** 3,702
**Method:** Raw rows minus distinct order_id.
```sql
SELECT (SELECT count(*) FROM stg)-(SELECT count(*) FROM dedup);
```

## Q11. Raw rows stamped in UTC
**Result:** 102,224
**Method:** source_system = legacy_pos (Z suffix).
```sql
SELECT count(*) FROM raw WHERE source_system='legacy_pos';
```

## Q12. Night orders per assigned user: control, free delivery; lift %
**Result:** control 0.6501; free delivery 0.7467; lift 14.85%
**Method:** All assigned users, zeros included.
```sql
WITH u AS (SELECT a.experiment_group g, a.customer_id, count(e.order_id) n FROM assign a LEFT JOIN econ e ON e.customer_id=a.customer_id AND e.night GROUP BY ALL),
m AS (SELECT avg(n) FILTER (g='control') c, avg(n) FILTER (g='free_delivery') f FROM u) SELECT c,f,100*(f/c-1) FROM m;
```

Shared tables are built by `sql/clean.sql`.