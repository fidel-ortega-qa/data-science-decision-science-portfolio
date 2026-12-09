# Código recuperado de cinco tablas de la entrega de ISU. Datos ficticios.

X <- c(1L, 2L, 3L)
X
typeof(X)
is.integer(X)

herramientas <- c("AutoCAD", "Revit", "R", "Excel", "Power BI")
herramientas
typeof(herramientas)
length(herramientas)

secuencia <- rep(c(1L, 2L, 3L), times = 20)
secuencia
length(secuencia)

calcular_imc <- function(peso_kg, estatura_m) {
  if (peso_kg <= 0 || estatura_m <= 0) {
    stop("El peso y la estatura deben ser mayores que cero.")
  }
  imc <- peso_kg / (estatura_m^2)
  return(round(imc, 2))
}

calcular_imc(70, 1.75)

personal_obra <- data.frame(
  id_empleado = 1:8,
  nombre = c("Ana", "Luis", "María", "Carlos", "Elena", "Jorge", "Sofía", "Raúl"),
  puesto = factor(c("Arquitecta", "Residente", "Dibujante", "Supervisor",
                    "Administrativa", "Topógrafo", "Proyectista", "Almacenista")),
  salario_mensual = c(28000, 24000, 18000, 30000, 17000, 22000, 21000, 16000),
  antiguedad_anios = c(4.5, 3, 1.5, 6, 2, 5, 2.5, 1),
  prestaciones = c(TRUE, TRUE, TRUE, TRUE, FALSE, TRUE, TRUE, FALSE),
  fecha_ingreso = as.Date(c("2022-02-15", "2023-01-10", "2024-08-01", "2020-06-20",
                            "2024-02-05", "2021-03-12", "2023-11-06", "2025-01-20")),
  horas_capacitacion = c(32, 24, 40, 18, 20, 28, 36, 12)
)

str(personal_obra)
summary(personal_obra)
mean(personal_obra$salario_mensual)
