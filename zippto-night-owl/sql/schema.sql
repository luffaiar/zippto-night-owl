CREATE UNIQUE INDEX order_pk ON orders(order_id);
CREATE INDEX order_by_period ON orders(since_launch, hour_band, city);
CREATE INDEX order_by_customer ON orders(customer_id);
CREATE UNIQUE INDEX assignment_pk ON assignments(customer_id);
CREATE UNIQUE INDEX store_night_pk ON store_nights(store_id,order_date);
CREATE VIEW launch_orders AS SELECT * FROM orders WHERE since_launch = 1;
CREATE VIEW night_orders AS SELECT * FROM launch_orders WHERE hour_band = 'Night';
-- Idle cost calculated independently, then added to margins; even an entirely idle city is visible.
CREATE VIEW city_band_economics AS
WITH by_order AS (
 SELECT city,hour_band,COUNT(*) AS orders,SUM(gmv) AS gmv,
 SUM(refund_gmv) AS refunds,SUM(discount) AS discounts,SUM(delivery_fee) AS fees,
 SUM(net_revenue) AS net_revenue,SUM(rider_cost) AS rider_cost,
 SUM(packaging_cost) AS packaging_cost,SUM(allocated_store_cost) AS allocated_store_cost,
 SUM(variable_margin) AS variable_margin
 FROM launch_orders GROUP BY city,hour_band
), idle AS (
 SELECT city,SUM(empty_cost) AS empty_cost FROM store_nights GROUP BY city
), dimensions AS (
 SELECT city,hour_band FROM by_order UNION SELECT city,'Night' FROM idle
)
SELECT d.city,d.hour_band,COALESCE(b.orders,0) AS orders,COALESCE(b.gmv,0) AS gmv,
 COALESCE(b.refunds,0) AS refunds,COALESCE(b.discounts,0) AS discounts,COALESCE(b.fees,0) AS fees,
 COALESCE(b.net_revenue,0) AS net_revenue,COALESCE(b.rider_cost,0) AS rider_cost,
 COALESCE(b.packaging_cost,0) AS packaging_cost,
 COALESCE(b.allocated_store_cost,0)+CASE WHEN d.hour_band='Night' THEN COALESCE(i.empty_cost,0) ELSE 0 END AS store_cost,
 COALESCE(b.variable_margin,0)-COALESCE(b.allocated_store_cost,0)-CASE WHEN d.hour_band='Night' THEN COALESCE(i.empty_cost,0) ELSE 0 END AS total_cm
FROM dimensions d LEFT JOIN by_order b ON d.city=b.city AND d.hour_band=b.hour_band
LEFT JOIN idle i ON d.city=i.city;
