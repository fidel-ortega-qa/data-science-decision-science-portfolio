PRAGMA foreign_keys=ON;
CREATE TABLE dim_period(period TEXT PRIMARY KEY, period_number INTEGER UNIQUE NOT NULL);
CREATE TABLE dim_month(month INTEGER PRIMARY KEY CHECK(month BETWEEN 1 AND 12));
CREATE TABLE dim_signal(signal TEXT PRIMARY KEY, sequence INTEGER UNIQUE NOT NULL);
CREATE TABLE fact_group(
 period TEXT REFERENCES dim_period NOT NULL, month INTEGER REFERENCES dim_month NOT NULL,
 records INTEGER NOT NULL CHECK(records>0), PRIMARY KEY(period,month)
);
CREATE TABLE fact_signal(
 period TEXT NOT NULL, month INTEGER NOT NULL, signal TEXT REFERENCES dim_signal NOT NULL,
 observed INTEGER NOT NULL CHECK(observed>=0), value_sum REAL NOT NULL,
 invalid INTEGER NOT NULL CHECK(invalid>=0), PRIMARY KEY(period,month,signal),
 FOREIGN KEY(period,month) REFERENCES fact_group
);
CREATE VIEW v_profile AS
SELECT s.period,s.month,s.signal,g.records,s.observed,s.invalid,s.value_sum,
 s.value_sum / NULLIF(s.observed,0) AS mean_value,
 s.observed * 1.0 / g.records AS coverage
FROM fact_signal s JOIN fact_group g USING(period,month);
CREATE VIEW v_monthly AS
SELECT month,signal,SUM(records) AS records,SUM(observed) AS observed,
 SUM(value_sum) AS value_sum,SUM(value_sum)/NULLIF(SUM(observed),0) AS mean_value,
 SUM(observed)*1.0/SUM(records) AS coverage
FROM v_profile GROUP BY month,signal;
