# Reporte de calidad de datos: HRIS legado

Fecha de corte: 2026-11-30 · Generado por `scripts/02_limpiar_validar.py` · Datos simulados

## Resumen

- Registros en el extracto: **592** (4 renglones duplicados eliminados)
- Empleados activos: **253** · bajas registradas desde 2024: **335**
- Hallazgos: **316** · corregidos automáticamente: **202** · pendientes de revisión: **114** (críticos: **15**)
- Correcciones de formato masivas: **2788** valores normalizados
- Activos sin ningún pendiente: **202 de 253 (79.8 %)**

## Calidad por campo, empleados activos (antes → después)

| Campo | Antes | Después |
|---|---:|---:|
| CURP válida (estructura + dígito verificador) | 92.7 % | 95.3 % |
| RFC válido y congruente con la CURP | 87.6 % | 93.3 % |
| NSS válido (11 dígitos + verificador) | 63.7 % | 94.1 % |
| Fechas en un solo formato | 70.3 % | 100.0 % |
| Sexo en catálogo (H/M) | 70.3 % | 99.2 % |
| Puesto en catálogo | 73.0 % | 100.0 % |
| Departamento en catálogo | 72.6 % | 100.0 % |
| Salario numérico | 88.4 % | 100.0 % |
| Estatus en catálogo | 25.5 % | 100.0 % |

## Hallazgos por regla

| Severidad | Regla | Acción | Casos |
|---|---|---|---:|
| Crítico | Salario por debajo del mínimo general 2026 ($315.04; art. 90 LFT) | Requiere revisión | 8 |
| Crítico | Baja no aplicada: tiene fecha de baja pero sigue activo (riesgo de pago indebido) | Requiere revisión | 4 |
| Crítico | Persona duplicada: misma CURP con dos números activos | Requiere revisión (se excluye de la carga al HRIS) | 3 |
| Alto | CURP inválida (estructura o dígito verificador) | Requiere revisión | 22 |
| Alto | NSS inválido (dígito verificador) | Requiere revisión | 19 |
| Alto | RFC faltante (no se puede timbrar la nómina) | Requiere revisión | 15 |
| Alto | NSS faltante (no se puede dar de alta en el IMSS) | Requiere revisión | 8 |
| Alto | RFC con formato inválido | Requiere revisión | 8 |
| Alto | Baja sin fecha de baja | Requiere revisión | 6 |
| Alto | CURP faltante | Requiere revisión | 6 |
| Alto | RFC no coincide con la CURP (primeros 10 caracteres) | Requiere revisión | 6 |
| Alto | Fecha de baja anterior al ingreso (fechas invertidas) | Corregido (fechas intercambiadas); confirmar con el expediente | 3 |
| Alto | Jefe directo dado de baja (organigrama desactualizado) | Requiere revisión | 3 |
| Alto | Jefe directo inexistente | Requiere revisión | 2 |
| Alto | Fecha de nacimiento distinta a la de la CURP | Requiere revisión | 1 |
| Medio | NSS sin cero inicial (Excel lo guardó como número) | Corregido automáticamente | 158 |
| Medio | Sexo capturado no coincide con la CURP | Corregido con la CURP | 7 |
| Medio | Turno faltante | Completado con el turno del supervisor | 4 |
| Medio | Sexo faltante y sin CURP válida para deducirlo | Requiere revisión | 2 |
| Bajo | Sexo faltante | Completado con la CURP | 6 |
| Bajo | Renglón duplicado exacto | Eliminado | 4 |
| Bajo | Área faltante | Completado con el área del jefe | 3 |
| Bajo | Área faltante | Requiere revisión | 1 |
| Info | Recontratación (misma persona, número nuevo) | Sin acción | 17 |

## Correcciones de formato (no se listan una por una)

| Campo | Valores normalizados |
|---|---:|
| estatus | 438 |
| nombre | 411 |
| tipo_personal | 405 |
| turno | 284 |
| tipo_contrato | 247 |
| puesto | 180 |
| departamento | 174 |
| sexo | 172 |
| fecha_ingreso | 151 |
| fecha_nacimiento | 137 |
| fecha_baja | 76 |
| salario_diario | 63 |
| rfc | 19 |
| curp | 16 |
| nss | 15 |

## Checador y horas extra

- Registros del checador: 11161 → 11039 válidos
- Semanas con horas extra: 8069 · semanas con más de 9 h (se pagan triples, art. 68 LFT): 1122

## Carga al HRIS (Odoo)

- Empleados listos para cargar: **250** (se excluyen duplicados y bajas)
- Relaciones jefe-colaborador: 244 · departamentos: 10 · puestos: 24
