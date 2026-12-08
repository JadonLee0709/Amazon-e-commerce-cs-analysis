-- 01_schema.sql
-- 분석에 사용하는 열만 담는 테이블을 만든다.
-- 실행: mysql -u root -p < sql/01_schema.sql

CREATE DATABASE IF NOT EXISTS amazon_cs
  DEFAULT CHARACTER SET utf8mb4;

USE amazon_cs;

DROP TABLE IF EXISTS orders;

CREATE TABLE orders (
    row_id             INT AUTO_INCREMENT PRIMARY KEY,  -- CSV 행 번호 (주문 1건 = 1행)
    purchase_date      DATE NULL,                       -- 원본은 text, 적재할 때 DATE로 변환
    category           VARCHAR(50)  NOT NULL,
    brand              VARCHAR(50)  NOT NULL,
    location           VARCHAR(50)  NOT NULL,
    rating             DOUBLE       NOT NULL,           -- 상품 평점 (1.5~5.0)
    seller_rating      DOUBLE       NOT NULL,           -- 판매자 평점 (2.5~5.0)
    discount           DOUBLE       NOT NULL,           -- 할인율 (%, 5~70)
    shipping_time_days TINYINT      NOT NULL,           -- 배송 기간 (일, 1~6)
    delivery_status    VARCHAR(20)  NOT NULL,
    is_returned        TINYINT(1)   NOT NULL,           -- 1 = 반품, 0 = 비반품

    INDEX idx_shipping (shipping_time_days),
    INDEX idx_category (category),
    INDEX idx_purchase_date (purchase_date)
);
