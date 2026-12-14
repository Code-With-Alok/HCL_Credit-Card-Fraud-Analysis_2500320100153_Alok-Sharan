-- =============================================================================
-- oracle_schema.sql
-- Project #7: Credit Card Transaction and Fraud Pattern Analysis
-- Oracle Database 19c / 21c Star-Schema DDL + Quarantine Audit Table
-- =============================================================================

-- Drop existing tables safely (run only if resetting schema)
-- DROP TABLE FACT_TRANSACTIONS CASCADE CONSTRAINTS;
-- DROP TABLE QUARANTINE_TRANSACTIONS CASCADE CONSTRAINTS;
-- DROP TABLE DIM_CARDS CASCADE CONSTRAINTS;
-- DROP TABLE DIM_CARDHOLDERS CASCADE CONSTRAINTS;
-- DROP TABLE DIM_MERCHANTS CASCADE CONSTRAINTS;
-- DROP TABLE DIM_DATE CASCADE CONSTRAINTS;

CREATE TABLE DIM_DATE (
    date_key     NUMBER(8)    PRIMARY KEY,
    full_date    DATE         NOT NULL UNIQUE,
    year         NUMBER(4)    NOT NULL,
    quarter      VARCHAR2(2)  NOT NULL CHECK (quarter IN ('Q1', 'Q2', 'Q3', 'Q4')),
    month_num    NUMBER(2)    NOT NULL CHECK (month_num BETWEEN 1 AND 12),
    month_name   VARCHAR2(3)  NOT NULL,
    day_of_week  VARCHAR2(3)  NOT NULL,
    is_weekend   NUMBER(1)    NOT NULL CHECK (is_weekend IN (0, 1))
);

CREATE TABLE DIM_CARDHOLDERS (
    cardholder_id     VARCHAR2(20) PRIMARY KEY,
    full_name_masked  VARCHAR2(50) NOT NULL,
    age_band          VARCHAR2(10) NOT NULL,
    income_band       VARCHAR2(15) NOT NULL,
    home_city         VARCHAR2(40) NOT NULL,
    home_region       VARCHAR2(15) NOT NULL,
    tenure_months     NUMBER(4)    NOT NULL CHECK (tenure_months > 0),
    risk_segment      VARCHAR2(15) NOT NULL CHECK (risk_segment IN ('Low', 'Medium', 'High'))
);

CREATE TABLE DIM_CARDS (
    card_id        VARCHAR2(20) PRIMARY KEY,
    cardholder_id  VARCHAR2(20) NOT NULL REFERENCES DIM_CARDHOLDERS(cardholder_id),
    card_tier      VARCHAR2(15) NOT NULL CHECK (card_tier IN ('Classic', 'Gold', 'Platinum', 'Signature')),
    network        VARCHAR2(15) NOT NULL CHECK (network IN ('Visa', 'Mastercard', 'RuPay')),
    credit_limit   NUMBER(12,2) NOT NULL CHECK (credit_limit > 0),
    issue_date     DATE         NOT NULL,
    card_status    VARCHAR2(15) NOT NULL CHECK (card_status IN ('Active', 'Blocked', 'Expired'))
);

CREATE TABLE DIM_MERCHANTS (
    merchant_id        VARCHAR2(20) PRIMARY KEY,
    merchant_name      VARCHAR2(60) NOT NULL,
    merchant_category  VARCHAR2(30) NOT NULL,
    merchant_city      VARCHAR2(40) NOT NULL,
    merchant_country   VARCHAR2(40) NOT NULL,
    is_high_risk_mcc   NUMBER(1)    NOT NULL CHECK (is_high_risk_mcc IN (0, 1))
);

CREATE TABLE FACT_TRANSACTIONS (
    txn_id              VARCHAR2(20) PRIMARY KEY,
    date_key            NUMBER(8)    NOT NULL REFERENCES DIM_DATE(date_key),
    card_id             VARCHAR2(20) NOT NULL REFERENCES DIM_CARDS(card_id),
    cardholder_id       VARCHAR2(20) NOT NULL REFERENCES DIM_CARDHOLDERS(cardholder_id),
    merchant_id         VARCHAR2(20) NOT NULL REFERENCES DIM_MERCHANTS(merchant_id),
    txn_timestamp       TIMESTAMP    NOT NULL,
    txn_hour            NUMBER(2)    NOT NULL CHECK (txn_hour BETWEEN 0 AND 23),
    txn_month           VARCHAR2(7)  NOT NULL,
    is_midnight_window  NUMBER(1)    NOT NULL CHECK (is_midnight_window IN (0, 1)),
    channel             VARCHAR2(25) NOT NULL CHECK (channel IN ('Online E-Com', 'POS Chip', 'Contactless', 'Mobile Wallet')),
    txn_city            VARCHAR2(40) NOT NULL,
    txn_country         VARCHAR2(40) NOT NULL,
    amount              NUMBER(12,2) NOT NULL CHECK (amount > 0 AND amount <= 5000000),
    txn_status          VARCHAR2(15) NOT NULL CHECK (txn_status IN ('Approved', 'Declined', 'Pending', 'Reversed')),
    is_international    NUMBER(1)    NOT NULL CHECK (is_international IN (0, 1)),
    is_fraud            NUMBER(1)    NOT NULL CHECK (is_fraud IN (0, 1)),
    flag_velocity       NUMBER(1)    NOT NULL CHECK (flag_velocity IN (0, 1)),
    flag_high_amount    NUMBER(1)    NOT NULL CHECK (flag_high_amount IN (0, 1)),
    flag_midnight_risk  NUMBER(1)    NOT NULL CHECK (flag_midnight_risk IN (0, 1)),
    flag_geo_jump       NUMBER(1)    NOT NULL CHECK (flag_geo_jump IN (0, 1)),
    rule_score          NUMBER(1)    NOT NULL CHECK (rule_score BETWEEN 0 AND 4),
    is_flagged          NUMBER(1)    NOT NULL CHECK (is_flagged IN (0, 1)),
    risk_tier           VARCHAR2(15) NOT NULL CHECK (risk_tier IN ('Low', 'High', 'Critical'))
);

-- Standalone Quarantine / Data-Quality Audit Table (intentionally decoupled from FKs)
CREATE TABLE QUARANTINE_TRANSACTIONS (
    quarantine_id      VARCHAR2(20) PRIMARY KEY,
    raw_txn_id         VARCHAR2(30),
    raw_card_id        VARCHAR2(30),
    raw_merchant_id    VARCHAR2(30),
    raw_timestamp      VARCHAR2(40),
    raw_amount         VARCHAR2(30),
    raw_channel        VARCHAR2(30),
    quarantine_reason  VARCHAR2(50) NOT NULL,
    detected_stage     VARCHAR2(40) NOT NULL
);

-- Analytical Performance Indexes
CREATE INDEX idx_fact_date     ON FACT_TRANSACTIONS(date_key);
CREATE INDEX idx_fact_card_ts  ON FACT_TRANSACTIONS(card_id, txn_timestamp);
CREATE INDEX idx_fact_merch    ON FACT_TRANSACTIONS(merchant_id);
CREATE INDEX idx_fact_fraud    ON FACT_TRANSACTIONS(is_fraud, is_flagged);
CREATE INDEX idx_fact_channel  ON FACT_TRANSACTIONS(channel);
