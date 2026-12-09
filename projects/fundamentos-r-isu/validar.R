# Preserve the accents in the recovered Word code on Windows installations
# that start R with the C locale.
if (.Platform$OS.type == "windows" && !l10n_info()[["UTF-8"]]) {
  invisible(Sys.setlocale("LC_CTYPE", "English_United States.utf8"))
}
source("src/edad.R", encoding="UTF-8")
# Recuperación literal de cinco tablas del documento académico.
scope <- new.env()
invisible(capture.output(source("src/ejercicios_recuperados.R", local=scope, encoding="UTF-8")))
stopifnot(identical(scope$X, 1:3), is.integer(scope$X), length(scope$herramientas) == 5,
          identical(scope$secuencia,rep(1:3,20)), scope$calcular_imc(70,1.75) == 22.86,
          inherits(try(scope$calcular_imc(0,1.75),silent=TRUE),"try-error"),
          nrow(scope$personal_obra) == 8, mean(scope$personal_obra$salario_mensual) == 22000)
cases <- list(0, 17, 18, 19, -1, "abc", "18", NA, Inf, 17.5)
expected <- c("menor","menor","mayor","mayor","invalida","invalida","mayor","invalida","invalida","invalida")
actual <- vapply(cases, clasificar_edad, character(1))
stopifnot(identical(actual, expected))
# Recalcular un resultado de la práctica de hipótesis sin depender de redondeos.
z <- (23 - 22) / (10 / sqrt(75))
p <- 2 * pnorm(-abs(z))
stopifnot(abs(z - 0.8660) < 0.0001, abs(p - 0.3865) < 0.0001)
message("Vectores, funcion, 8 registros ficticios, 10 casos de edad y prueba Z verificados.")
