CREATE UNIQUE INDEX uq_sample_category_code_alive ON sample_categories (code) WHERE is_deleted = false;
