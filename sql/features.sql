-- All sensors are strictly pre-decision. This view cannot read outcome data.
CREATE VIEW predictors AS
SELECT l.*,
       ROUND(MAX(t.temp_c)-l.target_c,4) AS peak,
       AVG(t.temp_c-l.target_c) AS avg_delta,
       MAX(t.temp_c)-MIN(t.temp_c) AS span,
       SUM(CASE WHEN t.temp_c > l.target_c+1.5 THEN 1 ELSE 0 END) AS elevated,
       AVG(CASE WHEN offset_min > -30 THEN t.temp_c END)
         - AVG(CASE WHEN offset_min <= -30 THEN t.temp_c END) AS trend,
       SUM(MAX(0.0,t.temp_c-l.target_c)) * 5.0 AS burden
FROM lots l JOIN telemetry t USING (lot)
WHERE t.offset_min < 0
GROUP BY l.lot;
