# Diccionario de datos

Fuente de verdad: `datos/limpio/`. Fecha de corte: 2026-11-30.

## empleados.csv (un renglón por número de empleado)

| Campo | Tipo | Descripción | Regla / fuente |
|---|---|---|---|
| num_empleado | entero | Identificador único en el HRIS | Llave primaria. Una recontratación recibe número nuevo |
| nombre_completo | texto | Nombre(s) + apellidos, con acentos recuperados | Formato título; partículas (de, la, del) en minúscula |
| sexo | H / M | Sexo registral | Si la CURP es válida, se toma de la CURP (posición 11) |
| fecha_nacimiento | fecha | | Debe coincidir con la CURP; si no, va a la cola de corrección |
| edad | entero | Años cumplidos al corte o a la baja | Calculado |
| curp | texto(18) | Clave Única de Registro de Población | Estructura + estado + dígito verificador |
| rfc | texto(13) | RFC persona física | Formato; primeros 10 caracteres = CURP |
| nss | texto(11) | Número de Seguridad Social (IMSS) | 11 dígitos + verificador Luhn. **Siempre texto**, nunca número |
| fecha_ingreso | fecha | Fecha de alta | Base de antigüedad, vacaciones y aguinaldo |
| antiguedad_anios | decimal | Años de servicio al corte o a la baja | Calculado |
| puesto | catálogo | Puesto según el tabulador 2026 | Debe existir en `tabulador.csv` |
| nivel | N1–N7 | Nivel del tabulador | Del tabulador |
| departamento | catálogo | 10 departamentos | Catálogo maestro |
| area | catálogo | Extrusión / Ensamble (solo Producción) | Si falta, se toma del supervisor |
| turno | catálogo | Primero (06–14) / Segundo (14–22) / Tercero (22–06) / Administrativo | Obligatorio para sindicalizados |
| tipo_personal | catálogo | Sindicalizado / Confianza | |
| tipo_contrato | catálogo | Tiempo indeterminado / Tiempo determinado / Periodo de prueba | |
| salario_diario | moneda | Salario diario nominal (MXN) | ≥ salario mínimo general vigente (art. 90 LFT) |
| compa_ratio | decimal | salario_diario ÷ punto medio de la banda | Solo activos. 1.00 = en el punto medio |
| jefe_directo | entero | num_empleado del jefe | Debe existir y estar activo |
| correo | texto | Correo corporativo | Obligatorio para personal de confianza |
| estatus | Activo / Baja | Estatus en el sistema | Debe ser congruente con fecha_baja |
| activo | booleano | Activo real: estatus Activo **y** sin fecha de baja | Úsalo en lugar de `estatus` para contar plantilla |
| fecha_baja | fecha | | Vacía en activos |
| motivo_baja | texto | | |
| tipo_baja | Voluntaria / Involuntaria | Renuncia y abandono = voluntaria | Calculado |
| baja_temprana_90d | booleano | Salió antes de 90 días | Calculado |
| recontratacion | booleano | La misma CURP ya trabajó antes en la planta | Calculado |
| problemas_abiertos | entero | Pendientes en la cola de corrección | De la bitácora |
| severidad_max | texto | Severidad más alta de sus pendientes | Crítico > Alto > Medio > Bajo |
| excluir_de_carga | booleano | Duplicado: no se carga al HRIS | |

## incidencias.csv (un renglón por empleado y día)

| Clave | Descripción | ¿Cuenta como ausentismo? |
|---|---|---|
| FI | Falta injustificada | Sí |
| PSG | Permiso sin goce de sueldo | Sí |
| IEG | Incapacidad por enfermedad general | Sí |
| IRT | Incapacidad por riesgo de trabajo | Sí |
| IMT | Incapacidad por maternidad | No (ausencia protegida; se reporta aparte) |
| VAC | Vacaciones | No (planeada) |
| PCG | Permiso con goce (incluye paternidad) | No (planeada) |
| RT | Retardo (campo `minutos`) | No (se mide aparte) |

Un evento de varios días comparte el mismo `folio`. Las incapacidades deben llevar `folio_incapacidad` del IMSS.

## horas_extra.csv

Horas extra por empleado y semana (la semana empieza en lunes). Art. 68 LFT: las primeras 9 horas de la semana se pagan dobles y las que pasan de 9, triples.

## Severidades de la bitácora

| Severidad | Significado | Ejemplo |
|---|---|---|
| Crítico | Riesgo legal o de dinero hoy | Salario bajo el mínimo, baja no aplicada, persona duplicada |
| Alto | Bloquea nómina, IMSS o timbrado | CURP, RFC o NSS inválidos o faltantes |
| Medio | Afecta reportes o se corrigió con una regla | Turno faltante, sexo contradictorio |
| Bajo | Cosmético o informativo | Área completada con la del jefe |
