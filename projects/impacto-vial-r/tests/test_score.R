source("src/score.R", encoding = "UTF-8")
d <- data.frame(state=c("OH","OH","CA"), month=c("2022-01","2022-01","2022-01"),
                severity=c(2L,3L,4L), reports=c(4L,2L,2L))
panel <- make_panel(d)
fit <- fit_baseline(panel)
test <- data.frame(state=c("OH","TX"),month="2022-07",reports=c(6L,2L),high=c(2L,1L))
held <- evaluate(test, fit)
stopifnot(abs(fit$national - 0.5) < 1e-10, all.equal(held$state_rate, c(1/3, 0.5)),
          identical(held$unseen, c(FALSE, TRUE)),
          abs(brier(c(1,0),c(2,1),c(0.5,0.1)) - (0.5 + 0.01)/3) < 1e-10,
          inherits(try(make_panel(rbind(d,d[1,])),silent=TRUE), "try-error"),
          inherits(try(make_panel(transform(d,reports=0L)),silent=TRUE), "try-error"))
message("R unit checks passed")
