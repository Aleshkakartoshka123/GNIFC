CREATE TABLE IF NOT EXISTS organizations (
    id INTEGER PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    legal_form VARCHAR(50) NOT NULL
);
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY
);

CREATE TABLE IF NOT EXISTS receipts (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    organization_id INTEGER NOT NULL REFERENCES organizations(id),
    invoice_id INTEGER NOT NULL,
    invoice_type INTEGER NOT NULL,
    payment_type VARCHAR(50) NOT NULL,
    check_sum NUMERIC(12, 2) NOT NULL,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS items (
    id SERIAL PRIMARY KEY,
    receipt_id INTEGER NOT NULL REFERENCES receipts(id),
    item_id INTEGER NOT NULL,
    name VARCHAR(255) NOT NULL,
    product_type VARCHAR(100) NOT NULL,
    price NUMERIC(12, 2) NOT NULL,
    quantity INTEGER NOT NULL,
    item_sum NUMERIC(12, 2) NOT NULL
);



CREATE TABLE IF NOT EXISTS sales_statistics (
    batch_id BIGINT PRIMARY KEY,
    total_revenue NUMERIC(14, 2) NOT NULL,
    receipt_count BIGINT NOT NULL,
    average_receipt NUMERIC(14, 2),
    unique_customers BIGINT NOT NULL,
    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


CREATE TABLE IF NOT EXISTS organization_sales_statistics (
    batch_id BIGINT NOT NULL
        REFERENCES sales_statistics(batch_id) ON DELETE CASCADE,
    organization VARCHAR(255) NOT NULL,
    total_revenue NUMERIC(14, 2) NOT NULL,
    receipt_count BIGINT NOT NULL,
    average_receipt NUMERIC(14, 2),
    PRIMARY KEY (batch_id, organization)
);


CREATE TABLE IF NOT EXISTS category_statistics (
    batch_id BIGINT NOT NULL
        REFERENCES sales_statistics(batch_id) ON DELETE CASCADE,
    category VARCHAR(100) NOT NULL,
    revenue NUMERIC(14, 2) NOT NULL,
    quantity BIGINT NOT NULL,
    PRIMARY KEY (batch_id, category)
);


CREATE TABLE IF NOT EXISTS payment_statistics (
    batch_id BIGINT NOT NULL
        REFERENCES sales_statistics(batch_id) ON DELETE CASCADE,
    payment_type VARCHAR(50) NOT NULL,
    revenue NUMERIC(14, 2) NOT NULL,
    receipt_count BIGINT NOT NULL,
    turnover_percent NUMERIC(6, 2) NOT NULL,
    PRIMARY KEY (batch_id, payment_type)
);

CREATE TABLE IF NOT EXISTS product_statistics (
    batch_id BIGINT NOT NULL
        REFERENCES sales_statistics(batch_id) ON DELETE CASCADE,
    product_name VARCHAR(255) NOT NULL,
    quantity_sold BIGINT NOT NULL,
    revenue NUMERIC(14, 2) NOT NULL,
    PRIMARY KEY (batch_id, product_name)
);


CREATE INDEX IF NOT EXISTS idx_sales_statistics_processed_at
    ON sales_statistics(processed_at);

CREATE INDEX IF NOT EXISTS idx_category_statistics_category
    ON category_statistics(category);

CREATE INDEX IF NOT EXISTS idx_payment_statistics_type
    ON payment_statistics(payment_type);
