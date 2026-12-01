-- Query 1: Varieties below their available-stock target, including zero-stock varieties.
-- The view excludes held/retired lots and includes varieties without lots.
SELECT v.variety_id, c.name AS crop_name, v.name AS variety_name,
       s.stock_target_seeds, s.available_seeds,
       s.stock_target_seeds - s.available_seeds AS shortfall_seeds
FROM variety AS v
JOIN crop AS c ON c.crop_id = v.crop_id
JOIN variety_stock AS s ON s.variety_id = v.variety_id
WHERE s.available_seeds < s.stock_target_seeds
ORDER BY c.name, v.name, v.variety_id;

-- Query 2: Lots whose latest germination test is strictly below 80%.
-- A higher test_id wins when tests for the same lot share the latest date.
-- Untested lots have no measured germination rate and are omitted.
WITH latest AS (
    SELECT t.*,
           ROW_NUMBER() OVER (
               PARTITION BY t.lot_id ORDER BY t.tested_on DESC, t.test_id DESC
           ) AS test_rank
    FROM germination_test AS t
)
SELECT l.lot_id, c.name AS crop_name, v.name AS variety_name,
       t.test_id, t.tested_on, t.seeds_tested, t.seeds_germinated,
       ROUND(100.0 * t.seeds_germinated / t.seeds_tested, 1) AS germination_pct
FROM latest AS t
JOIN seed_lot AS l ON l.lot_id = t.lot_id
JOIN variety AS v ON v.variety_id = l.variety_id
JOIN crop AS c ON c.crop_id = v.crop_id
WHERE t.test_rank = 1
  AND 1.0 * t.seeds_germinated / t.seeds_tested < 0.80
ORDER BY germination_pct, l.lot_id;

-- Query 3: Varieties ranked by seeds distributed in the selected season.
-- Season is [2026-06-02, 2026-08-31): start inclusive, end exclusive.
SELECT v.variety_id, SUM(i.seeds_issued) AS seeds_distributed,
       c.name AS crop_name, v.name AS variety_name,
       COUNT(DISTINCT d.distribution_id) AS distribution_count
FROM distribution AS d
JOIN distribution_item AS i ON i.distribution_id = d.distribution_id
JOIN seed_lot AS l ON l.lot_id = i.lot_id
JOIN variety AS v ON v.variety_id = l.variety_id
JOIN crop AS c ON c.crop_id = v.crop_id
WHERE d.distributed_on >= '2026-06-02'
  AND d.distributed_on < '2026-08-31'
GROUP BY v.variety_id, c.name, v.name
ORDER BY seeds_distributed DESC, v.variety_id;

-- Query 4: Every distribution line for lot 1, including repeat recipients.
-- The lot filter is on items, so other lots in the same distribution are omitted.
SELECT i.lot_id, m.member_id, m.name AS member_name,
       d.distribution_id, d.distributed_on, i.seeds_issued
FROM distribution_item AS i
JOIN distribution AS d ON d.distribution_id = i.distribution_id
JOIN member AS m ON m.member_id = d.member_id
WHERE i.lot_id = 1
ORDER BY d.distributed_on, d.distribution_id, m.member_id;

-- Query 5: Open assignments strictly overdue as of fixed date 2026-11-29.
SELECT g.assignment_id, c.name AS crop_name, v.name AS variety_name,
       grower.name AS grower_name, g.status, g.assigned_on, g.due_on,
       CAST(julianday('2026-11-29') - julianday(g.due_on) AS INTEGER) AS days_overdue,
       g.source_lot_id
FROM growout_assignment AS g
JOIN variety AS v ON v.variety_id = g.variety_id
JOIN crop AS c ON c.crop_id = v.crop_id
JOIN grower ON grower.grower_id = g.grower_id
WHERE g.status IN ('assigned', 'in_progress')
  AND g.due_on < '2026-11-29'
ORDER BY g.due_on, g.assignment_id;
