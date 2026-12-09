raw <- read.csv("data/state_month_severity.csv")
s <- read.csv("reports/holdout_by_state.csv")
m <- read.csv("reports/holdout_by_month.csv")
score <- read.csv("reports/scores.csv")
holdout <- subset(raw, month >= "2022-07" & month <= "2022-12")
stopifnot(nrow(m) == 6L, sum(s$reports) == sum(holdout$reports),
          sum(s$high) == sum(holdout$reports[holdout$severity >= 3L]),
          sum(s$high) == sum(m$high), sum(s$reports) == sum(m$reports),
          all(score$brier >= 0 & score$brier <= 1), !anyNA(s),
          file.info("reports/calibracion.png")$size > 0)
message("Aggregations and artifacts reconciled")
