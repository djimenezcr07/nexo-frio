-- Pre-decision: raw observations are allowed to fail. The original relational
-- schema is still enforced on eligible lots, never relaxed or overwritten.
CREATE INDEX raw_temp_by_lot ON raw_temp(lot, offset_min);
CREATE TEMP VIEW intake_status AS
WITH stats AS (
    SELECT lot, COUNT(*) AS received,
           COUNT(DISTINCT offset_min) AS distinct_minutes,
           SUM(CASE WHEN offset_min IS NULL OR offset_min NOT IN
                     (-60,-55,-50,-45,-40,-35,-30,-25,-20,-15,-10,-5)
                    THEN 1 ELSE 0 END) AS off_grid,
           SUM(CASE WHEN temp_c IS NULL OR abs(temp_c)>1.7976931348623157e308
                    THEN 1 ELSE 0 END) AS non_finite
      FROM raw_temp GROUP BY lot
)
SELECT l.lot, l.day, l.hub, COALESCE(s.received,0) AS readings,
       CASE WHEN s.off_grid>0 THEN 'off_grid'
            WHEN s.received>s.distinct_minutes THEN 'duplicate'
            WHEN s.non_finite>0 THEN 'invalid'
            WHEN COALESCE(s.distinct_minutes,0)<>12 THEN 'missing'
            ELSE 'ok' END AS code
  FROM raw_lots l LEFT JOIN stats s ON l.lot=s.lot;
