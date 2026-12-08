-- 03_sales_analysis.sql
-- 판매량 분석 (README 6~10번)을 SQL로 다시 집계한다.
-- 판매량 = 주문 건수 = COUNT(*)

USE amazon_cs;

-- name: brand_orders
-- 6. 브랜드별 판매량
SELECT brand,
       COUNT(*) AS orders
FROM orders
GROUP BY brand
ORDER BY orders DESC, brand;

-- name: monthly_top_category
-- 7. 월별 판매량 1위 카테고리
--    (1) CTE로 월 x 카테고리 주문 건수를 만들고
--    (2) 윈도우 함수 ROW_NUMBER로 달마다 순위를 매긴 뒤 1위만 남긴다.
--    동점이면 카테고리 이름 순서로 앞선 것을 1위로 한다 (pandas idxmax와 같은 기준).
WITH monthly AS (
    SELECT DATE_FORMAT(purchase_date, '%Y-%m') AS order_month,
           category,
           COUNT(*)                            AS orders
    FROM orders
    WHERE purchase_date IS NOT NULL
    GROUP BY order_month, category
),
ranked AS (
    SELECT order_month,
           category,
           orders,
           ROW_NUMBER() OVER (PARTITION BY order_month ORDER BY orders DESC, category) AS rn
    FROM monthly
)
SELECT order_month,
       category AS top_category,
       orders
FROM ranked
WHERE rn = 1
ORDER BY order_month;

-- name: monthly_orders
-- 7. 월별 전체 주문 건수 (2024-03처럼 며칠치만 있는 달 확인용)
SELECT DATE_FORMAT(purchase_date, '%Y-%m') AS order_month,
       COUNT(*)                            AS orders
FROM orders
WHERE purchase_date IS NOT NULL
GROUP BY order_month
ORDER BY order_month;

-- name: seller_rating_bins
-- 8. 판매자 평점 구간별 판매량과 반품률
--    pandas의 pd.cut(bins=5)와 같은 구간: 2.5~5.0을 0.5 폭으로 5개, 오른쪽 끝 포함 (a, b]
SELECT CASE
           WHEN seller_rating <= 3.0 THEN '(2.5, 3.0]'
           WHEN seller_rating <= 3.5 THEN '(3.0, 3.5]'
           WHEN seller_rating <= 4.0 THEN '(3.5, 4.0]'
           WHEN seller_rating <= 4.5 THEN '(4.0, 4.5]'
           ELSE                           '(4.5, 5.0]'
       END                                          AS seller_rating_bin,
       COUNT(*)                                     AS orders,
       ROUND(SUM(is_returned) * 100.0 / COUNT(*), 2) AS return_rate
FROM orders
GROUP BY seller_rating_bin
ORDER BY seller_rating_bin;

-- name: location_orders
-- 9. 지역별 주문 건수
SELECT location,
       COUNT(*) AS orders
FROM orders
GROUP BY location
ORDER BY location;

-- name: location_top_brand
-- 9. 지역별 판매량 1위 브랜드 (윈도우 함수 RANK 대신 ROW_NUMBER로 동점일 때 1개만)
WITH location_brand AS (
    SELECT location,
           brand,
           COUNT(*) AS orders
    FROM orders
    GROUP BY location, brand
)
SELECT location,
       brand AS top_brand,
       orders
FROM (
    SELECT location,
           brand,
           orders,
           ROW_NUMBER() OVER (PARTITION BY location ORDER BY orders DESC, brand) AS rn
    FROM location_brand
) t
WHERE rn = 1
ORDER BY location;

-- name: category_discount
-- 10. 카테고리별 평균 할인율, 판매량, 반품률
SELECT category,
       ROUND(AVG(discount), 2)                      AS avg_discount,
       COUNT(*)                                     AS orders,
       ROUND(SUM(is_returned) * 100.0 / COUNT(*), 2) AS return_rate
FROM orders
GROUP BY category
ORDER BY avg_discount DESC;
