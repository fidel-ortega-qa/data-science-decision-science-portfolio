-- Total input records at the period/month grain.
SELECT SUM(records) AS total_records FROM fact_group;
-- Weighted means compared at the endpoints of the extraction window.
SELECT month,signal,ROUND(mean_value,4) AS mean_value
FROM v_monthly WHERE month IN (1,12) AND signal IN ('dig_2','dig_8','dig_10')
ORDER BY signal,month;
-- Missing, invalid and observed cells for each measured signal.
SELECT signal,SUM(records-observed-invalid) AS missing_cells,SUM(invalid) AS invalid_cells,
       SUM(observed) AS observed
FROM v_profile GROUP BY signal ORDER BY signal;
-- Distinct period volumes.
SELECT period,SUM(records) AS records FROM fact_group GROUP BY period ORDER BY period;
