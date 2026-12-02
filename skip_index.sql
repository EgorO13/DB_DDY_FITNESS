CREATE INDEX idx_visit_date_only 
ON visit (visit_date);
ANALYZE visit;
/*
DROP INDEX IF EXISTS idx_visit_date_only;
ANALYZE;
*/

EXPLAIN (ANALYZE, BUFFERS)
SELECT COUNT(*) FROM visit WHERE EXTRACT(MONTH FROM visit_date) = 5;

EXPLAIN (ANALYZE, BUFFERS)
SELECT COUNT(*) FROM visit WHERE visit_date >= '2025-01-01';