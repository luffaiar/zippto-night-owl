-- Q01 | Delivered orders after cleaning (all 16 weeks)
SELECT COUNT(*) AS delivered_orders FROM orders;

-- Q02 | Net GMV by city since launch, ranked
SELECT RANK() OVER(ORDER BY SUM(net_gmv) DESC) AS rank, city,
 ROUND(SUM(net_gmv),2) AS net_gmv_inr
FROM launch_orders GROUP BY city ORDER BY rank;

-- Q03 | Share of delivered orders at night since launch
SELECT COUNT(*) AS all_orders, SUM(hour_band='Night') AS night_orders,
 ROUND(100.0*AVG(hour_band='Night'),4) AS night_share_pct
FROM launch_orders;

-- Q04 | Gross AOV by hour band since launch
SELECT hour_band, ROUND(AVG(gmv),2) AS aov_inr
FROM launch_orders GROUP BY hour_band ORDER BY hour_band DESC;

-- Q05 | On-time delivery percentage by hour band
SELECT hour_band, ROUND(100.0*AVG(on_time),4) AS on_time_pct
FROM launch_orders GROUP BY hour_band ORDER BY hour_band DESC;

-- Q06 | Contribution margin per order, full store-night calendar
SELECT hour_band, SUM(orders) AS orders,
 ROUND(SUM(total_cm),2) AS total_cm_inr,
 ROUND(SUM(total_cm)/NULLIF(SUM(orders),0),2) AS cm_per_order_inr
FROM city_band_economics GROUP BY hour_band ORDER BY hour_band DESC;

-- Q07 | City with the lowest contribution margin per night order
SELECT city, ROUND(total_cm/NULLIF(orders,0),2) AS night_cm_per_order_inr
FROM city_band_economics WHERE hour_band='Night' AND orders>0
ORDER BY total_cm/NULLIF(orders,0) ASC LIMIT 1;

-- Q08 | Night repeat rate (2+ lifetime-in-launch-window night orders)
WITH counts AS (SELECT customer_id,COUNT(*) AS n FROM night_orders GROUP BY customer_id)
SELECT COUNT(*) AS night_customers, SUM(n>=2) AS repeat_customers,
 ROUND(100.0*AVG(n>=2),4) AS repeat_rate_pct FROM counts;

-- Q09 | Refunded value as percent of gross GMV, attributed to original order
SELECT hour_band, ROUND(100.0*SUM(refund_gmv)/NULLIF(SUM(gmv),0),4) AS refund_rate_pct
FROM launch_orders GROUP BY hour_band ORDER BY hour_band DESC;

-- Q10 | Duplicate records removed (including duplicate refunds)
SELECT COUNT(*)-COUNT(DISTINCT order_id) AS duplicate_rows_removed FROM raw_orders;

-- Q11 | Raw rows stamped UTC (before cleaning)
SELECT COUNT(*) AS raw_utc_rows FROM raw_orders
WHERE source_system='legacy_pos' AND substr(created_at,-1)='Z';

-- Q12 | ITT night orders per assigned customer and relative lift
WITH user_orders AS (
 SELECT a.customer_id,a.experiment_group,COUNT(n.order_id) AS night_orders
 FROM assignments a LEFT JOIN night_orders n USING(customer_id)
 GROUP BY a.customer_id,a.experiment_group
), groups AS (
 SELECT experiment_group,COUNT(*) AS users,SUM(night_orders) AS orders,
 AVG(night_orders) AS frequency FROM user_orders GROUP BY experiment_group
)
SELECT experiment_group,users,orders,ROUND(frequency,6) AS orders_per_user,
 CASE WHEN experiment_group='free_delivery' THEN
 ROUND(100.0*(frequency/(SELECT frequency FROM groups WHERE experiment_group='control')-1),4)
 END AS lift_pct
FROM groups ORDER BY experiment_group DESC;
