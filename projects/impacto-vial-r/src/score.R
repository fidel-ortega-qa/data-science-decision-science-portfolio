# Compare two frozen empirical baselines on subsequent reports.
make_panel <- function(data) {
  required <- c("state", "month", "severity", "reports")
  stopifnot(all(required %in% names(data)), nrow(data) > 0,
            !anyNA(data[required]), all(data$severity %in% 1:4),
            all(data$reports > 0), all(data$reports == floor(data$reports)),
            !anyDuplicated(data[c("state","month","severity")]),
            all(grepl("^[0-9]{4}-(0[1-9]|1[012])$", data$month)))
  data$high <- ifelse(data$severity >= 3, data$reports, 0)
  aggregate(cbind(reports, high) ~ state + month, data, sum)
}

fit_baseline <- function(training) {
  stopifnot(nrow(training) > 0)
  by_state <- aggregate(cbind(reports, high) ~ state, training, sum)
  by_state$state_rate <- by_state$high / by_state$reports
  list(national = sum(by_state$high) / sum(by_state$reports), states = by_state)
}

brier <- function(high, total, probability) {
  stopifnot(length(high) == length(total), all(high >= 0 & high <= total),
            all(total > 0), all(probability >= 0 & probability <= 1))
  sum(high * (1 - probability)^2 + (total - high) * probability^2) / sum(total)
}

evaluate <- function(heldout, baseline) {
  stopifnot(nrow(heldout) > 0)
  heldout$state_rate <- baseline$states$state_rate[match(heldout$state, baseline$states$state)]
  heldout$unseen <- is.na(heldout$state_rate)
  heldout$state_rate[heldout$unseen] <- baseline$national
  heldout$expected <- heldout$reports * heldout$state_rate
  heldout
}
