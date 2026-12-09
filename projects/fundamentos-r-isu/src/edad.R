# La actividad toma edades enteras ya cumplidas y admite cero.
clasificar_edad <- function(valor) {
  if (length(valor) != 1L || is.logical(valor) || !is.atomic(valor)) {
    return("invalida")
  }
  numero <- suppressWarnings(as.numeric(as.character(valor)))
  if (!is.finite(numero) || numero < 0 || numero != floor(numero)) {
    return("invalida")
  }
  if (numero >= 18) "mayor" else "menor"
}
