CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- DROP EXISTING TABLES (safe re-run)
DROP TABLE IF EXISTS fact_sales CASCADE;
DROP TABLE IF EXISTS dim_customer CASCADE;
DROP TABLE IF EXISTS dim_product CASCADE;
DROP TABLE IF EXISTS dim_location CASCADE;
DROP TABLE IF EXISTS dim_ship_mode CASCADE;
DROP TABLE IF EXISTS dim_date CASCADE;

-- DIM DATE
CREATE TABLE dim_date (
    date_key        SERIAL PRIMARY KEY,
    full_date       DATE NOT NULL UNIQUE,
    year            INT NOT NULL,
    quarter         INT NOT NULL,
    month           INT NOT NULL,
    month_name      VARCHAR(20) NOT NULL,
    day             INT NOT NULL,
    day_of_week     VARCHAR(20) NOT NULL,
    is_weekend      BOOLEAN NOT NULL
);

-- DIM CUSTOMER (SCD TYPE 2)
CREATE TABLE dim_customer (
    customer_key    SERIAL PRIMARY KEY,
    customer_id     VARCHAR(20) NOT NULL,
    customer_name   VARCHAR(100) NOT NULL,
    segment         VARCHAR(50) NOT NULL,
    valid_from      DATE NOT NULL DEFAULT CURRENT_DATE,
    valid_to        DATE,
    is_current      BOOLEAN NOT NULL DEFAULT TRUE
);
CREATE UNIQUE INDEX idx_customer_current 
ON dim_customer(customer_id) 
WHERE is_current = TRUE;

-- DIM PRODUCT (SCD TYPE 2)
CREATE TABLE dim_product (
    product_key     SERIAL PRIMARY KEY,
    product_id      VARCHAR(30) NOT NULL,
    product_name    TEXT NOT NULL,
    category        VARCHAR(50) NOT NULL,
    sub_category    VARCHAR(50) NOT NULL,
    valid_from      DATE NOT NULL DEFAULT CURRENT_DATE,
    valid_to        DATE,
    is_current      BOOLEAN NOT NULL DEFAULT TRUE
);
CREATE UNIQUE INDEX idx_product_current 
ON dim_product(product_id) 
WHERE is_current = TRUE;

-- DIM LOCATION (SCD TYPE 1)
CREATE TABLE dim_location (
    location_key    SERIAL PRIMARY KEY,
    city            VARCHAR(100) NOT NULL,
    state           VARCHAR(100) NOT NULL,
    postal_code     VARCHAR(20) NOT NULL,
    country         VARCHAR(50) NOT NULL,
    region          VARCHAR(50) NOT NULL,
    UNIQUE (city, state, postal_code)
);

-- DIM SHIP MODE (SCD TYPE 0)
CREATE TABLE dim_ship_mode (
    ship_mode_key   SERIAL PRIMARY KEY,
    ship_mode       VARCHAR(50) NOT NULL UNIQUE
);

-- FACT SALES
CREATE TABLE fact_sales (
    sale_key        SERIAL PRIMARY KEY,
    row_id          INT NOT NULL UNIQUE,
    order_id        VARCHAR(30) NOT NULL,
    customer_key    INT NOT NULL REFERENCES dim_customer(customer_key),
    product_key     INT NOT NULL REFERENCES dim_product(product_key),
    location_key    INT NOT NULL REFERENCES dim_location(location_key),
    ship_mode_key   INT NOT NULL REFERENCES dim_ship_mode(ship_mode_key),
    order_date_key  INT NOT NULL REFERENCES dim_date(date_key),
    ship_date_key   INT NOT NULL REFERENCES dim_date(date_key),
    sales           NUMERIC(12,4) NOT NULL,
    days_to_ship    INT NOT NULL,
    created_at      TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_fact_customer  ON fact_sales(customer_key);
CREATE INDEX idx_fact_product   ON fact_sales(product_key);
CREATE INDEX idx_fact_location  ON fact_sales(location_key);
CREATE INDEX idx_fact_orderdate ON fact_sales(order_date_key);
CREATE INDEX idx_fact_shipdate  ON fact_sales(ship_date_key);