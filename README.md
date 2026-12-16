# HRIS de una planta de manufactura: de datos sucios a decisiones confiables

> Proyecto de portafolio · **datos 100 % simulados** · empresa ficticia ("Mangueras Industriales del Bajío", Querétaro, ~250 empleados en 3 turnos)

## El problema

La planta lleva su información de personal en un sistema legado y en Excel. Cada área captura a su manera, Excel se come los ceros del NSS, nadie aplica las bajas a tiempo y las vacaciones se piden en papel. Resultado: RR.HH. no confía en sus propios números y nómina corre riesgos legales.

## Qué hice

| Responsabilidad del puesto | Entregable | Estado |
|---|---|---|
| Gestión, actualización y **limpieza de datos** del HRIS | Proceso reproducible de limpieza y validación (Python) con **bitácora de cada corrección** y **cola de pendientes priorizada por severidad** | ✅ Listo |
| **Sistema de información de RR.HH.** | Migración del maestro limpio a **Odoo Empleados**: departamentos, puestos, organigrama y etiquetas por turno y tipo de personal | 🔄 Archivos de carga listos; migración en curso |
| Datos confiables para **la toma de decisiones** | Dashboard en **Power BI**: plantilla, rotación, bajas tempranas, ausentismo, horas extra y compensación | 🔄 En curso |
| **LFT y compensaciones** | Libro de Excel con vacaciones (art. 76, "vacaciones dignas"), prima vacacional, aguinaldo, SDI, horas extra dobles/triples, finiquito y compa-ratio contra tabulador | 🔄 En curso |
| **Automatización y digitalización** de procesos en papel | Rediseño de la solicitud de vacaciones: de formato en papel a formulario digital con aprobación del jefe, más la limpieza del rezago capturado a mano | 🔄 En curso |
| **Capacitación y soporte** a usuarios | Manual de una página para dar de alta personal sin errores y video corto de capacitación | 🔄 En curso |

## Resultados de la limpieza (empleados activos)

| Campo | Antes | Después |
|---|---:|---:|
| NSS válido (11 dígitos + verificador) | 63.7 % | 94.1 % |
| Fechas en un solo formato | 70.3 % | 100 % |
| Puesto en catálogo | 73.0 % | 100 % |
| Departamento en catálogo | 72.6 % | 100 % |
| Sexo en catálogo | 70.3 % | 99.2 % |
| Estatus en catálogo | 25.5 % | 100 % |

- **2,788** valores normalizados automáticamente y **316** hallazgos documentados.
- **15 hallazgos críticos** escalados a RR.HH.: salarios por debajo del mínimo 2026, bajas no aplicadas (riesgo de pago indebido) y personas duplicadas con dos números activos.
- **250** empleados listos para cargar al HRIS, con su organigrama completo.

Detalle completo: [reportes/reporte_calidad_datos.md](reportes/reporte_calidad_datos.md)

<!-- Agrega aquí capturas: Odoo (organigrama), dashboard (3 páginas) y Excel (calculadora LFT). -->

## Validaciones que aplica

- **CURP:** estructura, catálogo de estados y dígito verificador (algoritmo de RENAPO). **RFC:** formato y congruencia con la CURP. **NSS:** 11 dígitos y verificador Luhn, con recuperación del cero inicial que Excel elimina.
- **LFT:** salario ≥ mínimo general vigente (art. 90), ingreso a partir de los 18 años, horas extra por encima de 9 a la semana pagadas triples (art. 68).
- **Integridad:** estatus contra fechas, fechas invertidas, duplicados exactos y por persona (CURP), recontrataciones, jefes inexistentes o dados de baja, catálogos de puesto, departamento y turno.
- **Checador:** registros dobles, empleados inexistentes, incidencias posteriores a la baja e incapacidades sin folio del IMSS.

## Herramientas

Excel (Power Query, BUSCARX, validación de datos) · Power BI (modelo estrella, DAX) · Odoo Empleados (HRIS) · Python (pandas)

## Estructura

```
datos/crudo/      extractos del sistema legado (con errores a propósito)
datos/limpio/     maestro limpio, incidencias, horas extra, bitácora y cola de corrección
odoo/             archivos de carga para Odoo, en orden (00 → 05)
scripts/          generación de datos, reglas mexicanas (CURP, RFC, NSS, LFT) y limpieza
reportes/         reporte de calidad de datos
docs/             diccionario de datos (manual de usuario y diagramas: en curso)
excel/ powerbi/   libros de trabajo y dashboard (en curso)
```

## Reproducir

```bash
pip install pandas openpyxl
python scripts/01_generar_datos.py      # crea datos/crudo
python scripts/02_limpiar_validar.py    # crea datos/limpio, odoo/ y el reporte
```

Los datos se generan con semilla fija, así que se obtienen siempre los mismos resultados. Ninguna persona del conjunto existe; CURP, RFC y NSS son sintéticos.
