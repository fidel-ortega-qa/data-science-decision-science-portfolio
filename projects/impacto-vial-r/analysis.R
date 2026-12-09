source("src/score.R", encoding = "UTF-8")
args <- commandArgs(trailingOnly = TRUE)
path <- if (length(args)) args[1] else "data/state_month_severity.csv"
raw <- read.csv(path, stringsAsFactors = FALSE)
d <- make_panel(raw)
train <- subset(d, month >= "2022-01" & month <= "2022-06")
test <- subset(d, month >= "2022-07" & month <= "2022-12")
stopifnot(length(unique(train$month)) == 6L, length(unique(test$month)) == 6L,
          max(train$month) < min(test$month))
fit <- fit_baseline(train)
result <- evaluate(test, fit)
out <- "reports"
dir.create(out, showWarnings = FALSE)
scores <- data.frame(
  method = c("national", "by_state"),
  brier = c(brier(result$high, result$reports, fit$national),
            brier(result$high, result$reports, result$state_rate)))
write.csv(scores, file.path(out, "scores.csv"), row.names = FALSE)
summary_state <- aggregate(cbind(reports, high, expected) ~ state, result, sum)
summary_state$observed_pct <- 100 * summary_state$high / summary_state$reports
summary_state$expected_pct <- 100 * summary_state$expected / summary_state$reports
summary_state$error_pp <- summary_state$observed_pct - summary_state$expected_pct
summary_state <- summary_state[order(-summary_state$reports), ]
write.csv(summary_state, file.path(out, "holdout_by_state.csv"), row.names = FALSE)

each_month <- do.call(rbind, lapply(split(result, result$month), function(m) {
  data.frame(month = m$month[1], reports = sum(m$reports), high = sum(m$high),
             observed_pct = 100 * sum(m$high) / sum(m$reports),
             expected_pct = 100 * sum(m$expected) / sum(m$reports),
             national_brier = brier(m$high, m$reports, fit$national),
             state_brier = brier(m$high, m$reports, m$state_rate))
}))
write.csv(each_month, file.path(out, "holdout_by_month.csv"), row.names = FALSE)
# Review priorities emphasise absolute excess volume, regardless of state size.
summary_state$abs_error <- abs(summary_state$high - summary_state$expected)
priority <- summary_state[order(-summary_state$abs_error), ]
write.csv(priority, file.path(out, "review_priority.csv"), row.names = FALSE)

png(file.path(out, "calibracion.png"), width = 1400, height = 760, res = 135)
par(mar = c(4.5, 4.8, 3.3, 1))
top <- head(fit$states[order(-fit$states$reports), "state"], 8L)
chart <- summary_state[match(top, summary_state$state), ]
idx <- rev(seq_len(nrow(chart)))
xlim <- c(0, max(chart$expected_pct, chart$observed_pct) * 1.14)
plot(xlim, c(0.5,nrow(chart)+1.4), type = "n", xlab = "Porcentaje de reportes de impacto 3 o 4",
     ylab = "", yaxt = "n", bty = "n", main = "Impacto vial | Segundo semestre de 2022")
axis(2, at = idx, labels = chart$state, las = 2, tick = FALSE)
abline(v = axTicks(1), col = "grey92", lty = 1)
segments(chart$expected_pct, idx, chart$observed_pct, idx, col = "grey55", lwd = 2.5)
points(chart$expected_pct, idx, pch = 1, cex = 1.4, lwd = 2, col = "#963E20")
points(chart$observed_pct, idx, pch = 16, cex = 1.2, col = "#005568")
legend("topright", legend = c("Referencia enero-junio", "Observado julio-diciembre"),
       col = c("#963E20","#005568"), pch = c(1,16), bty = "n", cex = .9, horiz = TRUE)
invisible(dev.off())
summary <- c(total_rows = sum(raw$reports), strata = nrow(raw), regions = length(unique(d$state)),
  train = sum(train$reports), heldout = sum(result$reports), train_rate = fit$national,
  actual_rate = sum(result$high) / sum(result$reports), unseen_reports = sum(result$reports[result$unseen]),
  months_state_better = sum(each_month$state_brier < each_month$national_brier))
write.csv(data.frame(metric = names(summary), value = unname(summary)), file.path(out, "summary.csv"), row.names = FALSE)
message("Wrote reports. Holdout rows: ", sum(test$reports))
