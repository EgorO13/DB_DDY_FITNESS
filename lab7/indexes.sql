CREATE INDEX idx_product_date_staff_inc 
ON product (product_date, staff_id) 
INCLUDE (product_id, product_type, duration_min);

CREATE INDEX idx_visit_date_client 
ON visit (visit_date, client_id);

CREATE INDEX idx_pay_dock_2026_inc 
ON pay_dock (purchase_id) 
INCLUDE (price) 
WHERE payment_date BETWEEN '2026-01-01' AND '2026-12-31';

CREATE INDEX idx_booking_visited_inc 
ON booking (purchase_id) 
INCLUDE (product_id) 
WHERE status = 'visited';

ANALYZE;

/*
DROP INDEX IF EXISTS idx_product_date_staff_inc;
DROP INDEX IF EXISTS idx_visit_date_client;
DROP INDEX IF EXISTS idx_pay_dock_2026_inc;
DROP INDEX IF EXISTS idx_booking_visited_inc;
DROP INDEX IF EXISTS idx_visit_date_only;

ANALYZE;
*/