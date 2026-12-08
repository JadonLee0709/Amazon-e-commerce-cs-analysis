-- 02_return_analysis.sql
-- 반품 분석 (README 0~3, 5번)을 SQL로 다시 집계한다.
-- 각 쿼리 위의 "-- name:" 줄은 scripts/cross_check.py가 쿼리를 찾을 때 쓰는 이름이다.
-- 반품률은 SUM(is_returned) / COUNT(*) 로 계산한다. (is_returned가 0/1이므로 합계 = 반품 건수)

USE amazon_cs;

-- name: status_vs_return
-- 0. delivery_status와 is_returned 교차표 (pd.crosstab과 같은 결과)
SELECT delivery_status,
       SUM(is_returned = 0) AS not_returned,
       SUM(is_returned = 1) AS returned
FROM orders
GROUP BY delivery_status
ORDER BY delivery_status;

-- name: avg_by_return
-- 1~3. 반품 / 비반품 그룹별 평균 배송 기간, 상품 평점, 판매자 평점 (t-test에서 비교한 평균값)
SELECT is_returned,
       COUNT(*)                AS orders,
       AVG(shipping_time_days) AS avg_shipping_days,
       AVG(rating)             AS avg_rating,
       AVG(seller_rating)      AS avg_seller_rating
FROM orders
GROUP BY is_returned
ORDER BY is_returned;

-- name: return_rate_by_shipping
-- 1. 배송 기간별 반품률 (6일에서만 뛰는 계단형 패턴 확인)
SELECT shipping_time_days,
       COUNT(*)                                     AS orders,
       ROUND(SUM(is_returned) * 100.0 / COUNT(*), 2) AS return_rate
FROM orders
GROUP BY shipping_time_days
ORDER BY shipping_time_days;

-- name: return_rate_by_rating_floor
-- 2. 상품 평점 구간별 반품률 (FLOOR = 소수점 버림, 예: 3 = 3.0~3.9점)
SELECT FLOOR(rating)                                AS rating_floor,
       COUNT(*)                                     AS orders,
       ROUND(SUM(is_returned) * 100.0 / COUNT(*), 2) AS return_rate
FROM orders
GROUP BY FLOOR(rating)
ORDER BY rating_floor;

-- name: return_rate_by_category
-- 5. 카테고리별 반품률
SELECT category,
       COUNT(*)                                     AS orders,
       ROUND(SUM(is_returned) * 100.0 / COUNT(*), 2) AS return_rate
FROM orders
GROUP BY category
ORDER BY category;
