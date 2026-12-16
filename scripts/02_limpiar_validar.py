"""
02_limpiar_validar.py
Limpia y valida los extractos del sistema legado de RR.HH.

Qué hace:
  1. Normaliza formatos (nombres, fechas, catálogos, salarios, NSS).
  2. Valida reglas de negocio y legales (CURP, RFC, NSS, salario mínimo, estatus vs. fechas,
     duplicados, organigrama).
  3. Deja una BITÁCORA de cada hallazgo: qué se corrigió solo y qué necesita a una persona.
  4. Genera archivos limpios para Excel/Power BI y los archivos de carga para Odoo.

Uso:  python scripts/02_limpiar_validar.py
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from reglas_mx import RE_RFC, SALARIO_MINIMO, clave_texto, curp_valida, nss_valido, sin_acentos

CORTE = date(2026, 11, 30)
RAIZ = Path(__file__).resolve().parents[1]
CRUDO = RAIZ / "datos" / "crudo"
LIMPIO = RAIZ / "datos" / "limpio"
ODOO = RAIZ / "odoo"
REPORTES = RAIZ / "reportes"
ORDEN_SEV = {"Crítico": 1, "Alto": 2, "Medio": 3, "Bajo": 4, "Info": 5}
REVISAR = "Requiere revisión"

bitacora: list[dict] = []
formato = Counter()          # correcciones de formato masivas (no se listan una por una)


def registrar(origen, num, campo, valor, regla, severidad, accion, nuevo=""):
    bitacora.append({"origen": origen, "num_empleado": num, "campo": campo, "valor_original": valor,
                     "valor_nuevo": nuevo, "regla": regla, "severidad": severidad, "accion": accion})


# ---------------------------------------------------------------- Catálogos maestros
tab = pd.read_excel(CRUDO / "tabulador_salarial_2026.xlsx")
tab.columns = [c.lower() for c in tab.columns]
TAB = tab.set_index("puesto")


def catalogo(canonicos, alias=None):
    cat = {clave_texto(v): v for v in canonicos}
    cat.update({clave_texto(k): v for k, v in (alias or {}).items()})
    return cat


CAT_PUESTO = catalogo(tab["puesto"], {
    "Operador Prod.": "Operador de producción", "OP. PRODUCCION": "Operador de producción",
    "operador produccion": "Operador de producción",
    "Op. Especializado": "Operador especializado", "OPERADOR ESP.": "Operador especializado",
    "INSPECTOR CALIDAD": "Inspector de calidad", "Insp. Calidad": "Inspector de calidad",
    "TECNICO MANTENIMIENTO": "Técnico de mantenimiento", "Tec. Mantto.": "Técnico de mantenimiento",
    "TÉCNICO DE MANTTO": "Técnico de mantenimiento", "Op. Montacargas": "Montacarguista",
    "SUPERVISOR PRODUCCION": "Supervisor de producción", "Sup. Producción": "Supervisor de producción",
    "ANALISTA RH": "Analista de recursos humanos", "Analista de RRHH": "Analista de recursos humanos",
})
DEPTOS = ["Dirección", "Producción", "Calidad", "Mantenimiento", "Almacén y Logística", "Ingeniería",
          "Recursos Humanos", "Finanzas", "Compras", "Seguridad e Higiene"]
CAT_DEPTO = catalogo(DEPTOS, {
    "Prod.": "Producción", "Mantto.": "Mantenimiento", "Almacen": "Almacén y Logística",
    "Logistica": "Almacén y Logística", "RRHH": "Recursos Humanos", "RH": "Recursos Humanos",
    "EHS": "Seguridad e Higiene", "Contabilidad": "Finanzas", "Gerencia de Planta": "Dirección",
})
CAT_TURNO = catalogo(["Primero", "Segundo", "Tercero", "Administrativo"], {
    "1": "Primero", "1er turno": "Primero", "1ro": "Primero", "2": "Segundo", "2do turno": "Segundo",
    "3": "Tercero", "3er turno": "Tercero", "Adm.": "Administrativo",
})
CAT_PERSONAL = catalogo(["Sindicalizado", "Confianza"], {"Sind.": "Sindicalizado", "Conf.": "Confianza"})
CAT_CONTRATO = catalogo(["Tiempo indeterminado", "Tiempo determinado", "Periodo de prueba"])
CAT_ESTATUS = catalogo(["Activo", "Baja"], {"A": "Activo", "B": "Baja", "Inactivo": "Baja"})
CAT_AREA = catalogo(["Extrusión", "Ensamble"])
SEXO = {"h": "H", "hombre": "H", "masculino": "H", "m": "M", "mujer": "M", "femenino": "M", "f": "M"}


def normalizar(valor, cat, num, campo):
    k = clave_texto(valor)
    if not k:
        return ""
    if k in cat:
        if cat[k] != valor:
            formato[campo] += 1
        return cat[k]
    registrar("empleados", num, campo, valor, "Valor fuera de catálogo", "Medio", REVISAR)
    return str(valor).strip()


# ---------------------------------------------------------------- Nombres
PARTICULAS = {"de", "la", "del", "los", "las", "y"}
raw = pd.read_excel(CRUDO / "empleados_sistema_legado.xlsx", dtype=str, keep_default_na=False)
COLS_NOMBRE = ["NOMBRE", "APELLIDO_PATERNO", "APELLIDO_MATERNO"]

# El sistema perdió acentos en muchas capturas. Los recuperamos con las capturas que sí los tienen.
acentos: dict[str, Counter] = defaultdict(Counter)
for col in COLS_NOMBRE:
    for val in raw[col]:
        for w in str(val).split():
            if w != sin_acentos(w):
                acentos[sin_acentos(w).lower()][w[:1].upper() + w[1:].lower()] += 1
ACENTOS = {k: c.most_common(1)[0][0] for k, c in acentos.items()}


def limpiar_nombre(s: str) -> str:
    salida = []
    for i, w in enumerate(str(s).lower().split()):
        if i > 0 and w in PARTICULAS:
            salida.append(w)
        elif w == sin_acentos(w) and w in ACENTOS:
            salida.append(ACENTOS[w])
        else:
            salida.append(w[:1].upper() + w[1:])
    return " ".join(salida)


# ---------------------------------------------------------------- Fechas
MESES = {m: i + 1 for i, m in enumerate(["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"])}
FMT_OFICIAL = re.compile(r"^\d{2}/\d{2}/\d{4}$")


def parse_fecha(s: str) -> date | None:
    s = str(s).strip().lower()
    if not s:
        return None
    try:
        if re.fullmatch(r"\d{4,5}", s):                                   # número de serie de Excel
            return date(1899, 12, 30) + timedelta(days=int(s))
        if m := re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", s):
            return date(int(m[3]), int(m[2]), int(m[1]))
        if m := re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", s):
            return date(int(m[1]), int(m[2]), int(m[3]))
        if m := re.fullmatch(r"(\d{1,2})-([a-z]{3})-(\d{2})", s):
            yy = int(m[3])
            return date(2000 + yy if yy <= CORTE.year % 100 else 1900 + yy, MESES[m[2]], int(m[1]))
    except (ValueError, KeyError):
        return None
    return None


def fecha(valor, num, campo):
    d = parse_fecha(valor)
    if valor and d is None:
        registrar("empleados", num, campo, valor, "Fecha ilegible", "Alto", REVISAR)
    elif valor and not FMT_OFICIAL.match(str(valor)):
        formato[campo] += 1
    return d


def es_numero(s) -> bool:
    try:
        float(s)
        return True
    except ValueError:
        return False


# ---------------------------------------------------------------- 1. Duplicados exactos
n_extracto = len(raw)
exactos = raw.duplicated(keep="first")
for num in raw.loc[exactos, "NUM_EMP"]:
    registrar("empleados", int(num), "registro", "", "Renglón duplicado exacto", "Bajo", "Eliminado")
emp = raw[~exactos].copy()

# ---------------------------------------------------------------- 2. Limpieza campo por campo
filas = []
for _, r in emp.iterrows():
    num = int(r.NUM_EMP)
    nom, ap_p, ap_m = (limpiar_nombre(r[c]) for c in COLS_NOMBRE)
    if (nom, ap_p, ap_m) != tuple(str(r[c]) for c in COLS_NOMBRE):
        formato["nombre"] += 1
    f_nac = fecha(r.FECHA_NAC, num, "fecha_nacimiento")
    f_ing = fecha(r.FECHA_INGRESO, num, "fecha_ingreso")
    f_baja = fecha(r.FECHA_BAJA, num, "fecha_baja")

    curp = re.sub(r"\s", "", r.CURP).upper()
    if curp != r.CURP:
        formato["curp"] += 1
    curp_ok = curp_valida(curp)
    if not curp:
        registrar("empleados", num, "curp", "", "CURP faltante", "Alto", REVISAR)
    elif not curp_ok:
        registrar("empleados", num, "curp", curp, "CURP inválida (estructura o dígito verificador)", "Alto", REVISAR)

    # La CURP validada es la fuente de verdad para sexo y fecha de nacimiento.
    sexo_cap = SEXO.get(clave_texto(r.SEXO), "")
    if curp_ok:
        sexo = curp[10]
        if sexo_cap and sexo_cap != sexo:
            registrar("empleados", num, "sexo", r.SEXO, "Sexo capturado no coincide con la CURP", "Medio",
                      "Corregido con la CURP", sexo)
        elif not sexo_cap:
            registrar("empleados", num, "sexo", "", "Sexo faltante", "Bajo", "Completado con la CURP", sexo)
        elif sexo_cap != r.SEXO:
            formato["sexo"] += 1
        # Ojo: el dígito verificador no atrapa todo (1 de cada 10 errores pasa). Si las dos fuentes
        # no coinciden, no se adivina cuál está bien: lo revisa una persona con el expediente.
        siglo = 1900 if curp[16].isdigit() else 2000
        nac_curp = date(siglo + int(curp[4:6]), int(curp[6:8]), int(curp[8:10]))
        if f_nac is None and 16 <= (CORTE - nac_curp).days / 365.25 <= 80:
            registrar("empleados", num, "fecha_nacimiento", "", "Fecha de nacimiento faltante", "Bajo",
                      "Completado con la CURP", nac_curp)
            f_nac = nac_curp
        elif f_nac != nac_curp:
            registrar("empleados", num, "fecha_nacimiento", f_nac or "",
                      "Fecha de nacimiento distinta a la de la CURP", "Alto", REVISAR, nac_curp)
    else:
        sexo = sexo_cap
        if not sexo:
            registrar("empleados", num, "sexo", r.SEXO, "Sexo faltante y sin CURP válida para deducirlo", "Medio", REVISAR)

    rfc = re.sub(r"\s", "", r.RFC).upper()
    if rfc != r.RFC:
        formato["rfc"] += 1
    if not rfc:
        registrar("empleados", num, "rfc", "", "RFC faltante (no se puede timbrar la nómina)", "Alto", REVISAR)
    elif not RE_RFC.match(rfc):
        registrar("empleados", num, "rfc", rfc, "RFC con formato inválido", "Alto", REVISAR)
    elif curp_ok and rfc[:10] != curp[:10]:
        registrar("empleados", num, "rfc", rfc, "RFC no coincide con la CURP (primeros 10 caracteres)", "Alto", REVISAR)

    nss = re.sub(r"\D", "", r.NSS)
    if nss != r.NSS and len(r.NSS) != 10:
        formato["nss"] += 1
    if len(nss) == 10 and nss_valido("0" + nss):
        registrar("empleados", num, "nss", r.NSS, "NSS sin cero inicial (Excel lo guardó como número)", "Medio",
                  "Corregido automáticamente", "0" + nss)
        nss = "0" + nss
    if not nss:
        registrar("empleados", num, "nss", "", "NSS faltante (no se puede dar de alta en el IMSS)", "Alto", REVISAR)
    elif not nss_valido(nss):
        registrar("empleados", num, "nss", r.NSS, "NSS inválido (dígito verificador)", "Alto", REVISAR)

    sal_txt = re.sub(r"[\s$,]", "", r.SALARIO_DIARIO)
    if sal_txt != r.SALARIO_DIARIO:
        formato["salario_diario"] += 1
    salario = round(float(sal_txt), 2) if es_numero(sal_txt) else None
    if salario is None:
        registrar("empleados", num, "salario_diario", r.SALARIO_DIARIO, "Salario no numérico", "Alto", REVISAR)

    correo = r.CORREO.strip().lower()
    if correo and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[a-z]{2,}", correo):
        registrar("empleados", num, "correo", r.CORREO, "Correo con formato inválido", "Medio", REVISAR)

    filas.append({
        "num_empleado": num, "nombre": nom, "apellido_paterno": ap_p, "apellido_materno": ap_m,
        "sexo": sexo, "fecha_nacimiento": f_nac, "curp": curp, "rfc": rfc, "nss": nss,
        "fecha_ingreso": f_ing,
        "puesto": normalizar(r.PUESTO, CAT_PUESTO, num, "puesto"),
        "departamento": normalizar(r.DEPARTAMENTO, CAT_DEPTO, num, "departamento"),
        "area": normalizar(r.AREA, CAT_AREA, num, "area"),
        "turno": normalizar(r.TURNO, CAT_TURNO, num, "turno"),
        "tipo_personal": normalizar(r.TIPO_PERSONAL, CAT_PERSONAL, num, "tipo_personal"),
        "tipo_contrato": normalizar(r.TIPO_CONTRATO, CAT_CONTRATO, num, "tipo_contrato"),
        "salario_diario": salario,
        "jefe_directo": int(r.JEFE_DIRECTO) if r.JEFE_DIRECTO.strip() else None,
        "correo": correo,
        "estatus": normalizar(r.ESTATUS, CAT_ESTATUS, num, "estatus"),
        "fecha_baja": f_baja,
        "motivo_baja": r.MOTIVO_BAJA.strip(),
    })

cl = pd.DataFrame(filas).set_index("num_empleado", drop=False)

# ---------------------------------------------------------------- 3. Reglas entre campos
for n, x in cl.iterrows():
    if x.fecha_baja and x.fecha_ingreso and x.fecha_baja < x.fecha_ingreso:
        cl.at[n, "fecha_ingreso"], cl.at[n, "fecha_baja"] = x.fecha_baja, x.fecha_ingreso
        registrar("empleados", n, "fecha_baja", x.fecha_baja, "Fecha de baja anterior al ingreso (fechas invertidas)",
                  "Alto", "Corregido (fechas intercambiadas); confirmar con el expediente", x.fecha_ingreso)
    if x.estatus == "Baja" and x.fecha_baja is None:
        registrar("empleados", n, "fecha_baja", "", "Baja sin fecha de baja", "Alto", REVISAR)
    if x.estatus == "Activo" and x.fecha_baja is not None and x.fecha_baja <= CORTE:
        registrar("empleados", n, "estatus", x.estatus,
                  "Baja no aplicada: tiene fecha de baja pero sigue activo (riesgo de pago indebido)", "Crítico", REVISAR)
    if x.fecha_nacimiento and x.fecha_ingreso and (x.fecha_ingreso - x.fecha_nacimiento).days < 18 * 365:
        registrar("empleados", n, "fecha_nacimiento", x.fecha_nacimiento, "Ingresó siendo menor de 18 años", "Crítico", REVISAR)

cl["activo"] = (cl.estatus == "Activo") & cl.fecha_baja.isna()
ACTIVOS = set(cl.index[cl.activo])
cl["recontratacion"] = False
cl["excluir_de_carga"] = False

# Duplicados de persona (misma CURP válida con varios números de empleado)
for curp, g in cl[cl.curp.map(curp_valida)].groupby("curp"):
    if len(g) < 2:
        continue
    act = g[g.activo]
    if len(act) > 1:
        conserva = act.num_empleado.min()
        for n in act.num_empleado:
            if n != conserva:
                cl.at[n, "excluir_de_carga"] = True
                registrar("empleados", n, "curp", curp,
                          "Persona duplicada: misma CURP con dos números activos", "Crítico",
                          REVISAR + " (se excluye de la carga al HRIS)", f"Se conserva el {conserva}")
    else:
        ultimo = g.sort_values("fecha_ingreso").num_empleado.iloc[-1]
        cl.at[ultimo, "recontratacion"] = True
        registrar("empleados", ultimo, "curp", curp, "Recontratación (misma persona, número nuevo)", "Info", "Sin acción")

# Organigrama, área y turno
for n in sorted(ACTIVOS):
    x = cl.loc[n]
    j = x.jefe_directo
    if x.puesto != "Gerente de planta":
        if j is None or pd.isna(j):
            registrar("empleados", n, "jefe_directo", "", "Sin jefe directo", "Medio", REVISAR)
        elif j not in cl.index:
            registrar("empleados", n, "jefe_directo", j, "Jefe directo inexistente", "Alto", REVISAR)
        elif j not in ACTIVOS:
            registrar("empleados", n, "jefe_directo", j, "Jefe directo dado de baja (organigrama desactualizado)",
                      "Alto", REVISAR)
    jefe = cl.loc[j] if (j is not None and not pd.isna(j) and j in cl.index) else None
    if x.departamento == "Producción" and not x.area:
        if jefe is not None and jefe.area:
            cl.at[n, "area"] = jefe.area
            registrar("empleados", n, "area", "", "Área faltante", "Bajo", "Completado con el área del jefe", jefe.area)
        else:
            registrar("empleados", n, "area", "", "Área faltante", "Bajo", REVISAR)
    if x.tipo_personal == "Sindicalizado" and not x.turno:
        if jefe is not None and jefe.puesto == "Supervisor de producción" and jefe.turno:
            cl.at[n, "turno"] = jefe.turno
            registrar("empleados", n, "turno", "", "Turno faltante", "Medio", "Completado con el turno del supervisor", jefe.turno)
        else:
            registrar("empleados", n, "turno", "", "Turno faltante", "Medio", REVISAR)
    if x.tipo_personal == "Confianza" and not x.correo:
        registrar("empleados", n, "correo", "", "Personal de confianza sin correo", "Bajo", REVISAR)

# Compensación
cl["nivel"] = cl.puesto.map(TAB["nivel"])
cl["compa_ratio"] = None
for n in sorted(ACTIVOS):
    x = cl.loc[n]
    if x.salario_diario is None or pd.isna(x.salario_diario) or x.puesto not in TAB.index:
        continue
    banda = TAB.loc[x.puesto]
    cl.at[n, "compa_ratio"] = round(x.salario_diario / banda.salario_medio, 3)
    if x.salario_diario < SALARIO_MINIMO[CORTE.year]:
        registrar("empleados", n, "salario_diario", x.salario_diario,
                  f"Salario por debajo del mínimo general {CORTE.year} (${SALARIO_MINIMO[CORTE.year]}; art. 90 LFT)",
                  "Crítico", REVISAR)
    elif not banda.salario_min <= x.salario_diario <= banda.salario_max:
        registrar("empleados", n, "salario_diario", x.salario_diario, "Salario fuera de la banda del tabulador",
                  "Bajo", "Revisar con Compensaciones")

# Columnas derivadas para análisis
ref = cl.fecha_baja.where(cl.fecha_baja.notna(), CORTE)
cl["nombre_completo"] = (cl.nombre + " " + cl.apellido_paterno + " " + cl.apellido_materno).str.strip()
cl["antiguedad_anios"] = [round((r - i).days / 365.25, 2) if i else None for r, i in zip(ref, cl.fecha_ingreso)]
cl["edad"] = [int((r - b).days // 365.25) if b else None for r, b in zip(ref, cl.fecha_nacimiento)]
cl["tipo_baja"] = cl.motivo_baja.map(lambda m: "" if not m else
                                     "Voluntaria" if m.startswith(("Renuncia", "Abandono")) else "Involuntaria")
cl["baja_temprana_90d"] = [bool(b and i and (b - i).days < 90) for b, i in zip(cl.fecha_baja, cl.fecha_ingreso)]

bit = pd.DataFrame(bitacora)
pend = bit[bit.accion.str.startswith(REVISAR)]
abiertos = pend[pend.origen == "empleados"].groupby("num_empleado").severidad
cl["problemas_abiertos"] = cl.num_empleado.map(abiertos.size()).fillna(0).astype(int)
cl["severidad_max"] = cl.num_empleado.map(abiertos.agg(lambda s: min(s, key=ORDEN_SEV.get))).fillna("")

# ---------------------------------------------------------------- 4. Checador y horas extra
inc = pd.read_csv(CRUDO / "checador_incidencias_2025_2026.csv", encoding="cp1252", dtype=str, keep_default_na=False)
n_inc = len(inc)
dup_inc = inc.duplicated()
if dup_inc.any():
    registrar("checador", "", "registro", "", f"Registros duplicados del checador ({dup_inc.sum()})", "Bajo", "Eliminados")
inc = inc[~dup_inc].copy()
inc["NUM_EMP"] = inc.NUM_EMP.astype(int)
inc["FECHA"] = pd.to_datetime(inc.FECHA).dt.date
fantasma = ~inc.NUM_EMP.isin(cl.index)
for _, x in inc[fantasma].iterrows():
    registrar("checador", x.NUM_EMP, "num_empleado", x.NUM_EMP, "Incidencia de un empleado inexistente", "Alto", "Excluida")
inc = inc[~fantasma]
baja_emp = inc.NUM_EMP.map(cl.fecha_baja)
tardia = baja_emp.notna() & (inc.FECHA > baja_emp)
for _, x in inc[tardia].iterrows():
    registrar("checador", x.NUM_EMP, "fecha", x.FECHA, "Incidencia posterior a la fecha de baja", "Alto", "Excluida")
inc = inc[~tardia]
sin_folio = inc[inc.CLAVE.isin(["IEG", "IRT", "IMT"]) & (inc.FOLIO_INCAPACIDAD == "")].drop_duplicates("FOLIO")
for _, x in sin_folio.iterrows():
    registrar("checador", x.NUM_EMP, "folio_incapacidad", x.FOLIO,
              "Incapacidad sin folio IMSS (no se puede soportar el descuento)", "Medio", REVISAR)
inc.columns = [c.lower() for c in inc.columns]
inc = inc.rename(columns={"num_emp": "num_empleado"})
inc["cuenta_ausentismo"] = inc.clave.isin(["FI", "PSG", "IEG", "IRT"])

he = pd.read_csv(CRUDO / "horas_extra_semanales.csv")
he.columns = ["semana_inicio", "num_empleado", "horas_extra"]
he = he[he.num_empleado.isin(cl.index) & (he.horas_extra > 0)]
n_he_triples = int((he.horas_extra > 9).sum())

# ---------------------------------------------------------------- 5. Guardar datos limpios
LIMPIO.mkdir(parents=True, exist_ok=True)
columnas = ["num_empleado", "nombre_completo", "nombre", "apellido_paterno", "apellido_materno", "sexo",
            "fecha_nacimiento", "edad", "curp", "rfc", "nss", "fecha_ingreso", "antiguedad_anios", "puesto", "nivel",
            "departamento", "area", "turno", "tipo_personal", "tipo_contrato", "salario_diario", "compa_ratio",
            "jefe_directo", "correo", "estatus", "activo", "fecha_baja", "motivo_baja", "tipo_baja",
            "baja_temprana_90d", "recontratacion", "problemas_abiertos", "severidad_max", "excluir_de_carga"]
salida = cl[columnas].copy()
salida["jefe_directo"] = salida.jefe_directo.astype("Int64")
salida.to_csv(LIMPIO / "empleados.csv", index=False, encoding="utf-8-sig")
inc.to_csv(LIMPIO / "incidencias.csv", index=False, encoding="utf-8-sig")
he.to_csv(LIMPIO / "horas_extra.csv", index=False, encoding="utf-8-sig")
tab.to_csv(LIMPIO / "tabulador.csv", index=False, encoding="utf-8-sig")
bit["orden"] = bit.severidad.map(ORDEN_SEV)
bit = bit.sort_values(["orden", "regla", "num_empleado"], key=lambda s: s.astype(str)).drop(columns="orden")
bit.to_csv(LIMPIO / "bitacora_correcciones.csv", index=False, encoding="utf-8-sig")
cola = bit[bit.accion.str.startswith(REVISAR)]
cola.to_csv(LIMPIO / "cola_de_correccion.csv", index=False, encoding="utf-8-sig")

# ---------------------------------------------------------------- 6. Archivos de carga para Odoo
ODOO.mkdir(exist_ok=True)


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", clave_texto(s)).strip("_")


carga = cl[cl.activo & ~cl.excluir_de_carga].copy()
etiquetas = ["Sindicalizado", "Confianza", "Turno Primero", "Turno Segundo", "Turno Tercero", "Administrativo"]
pd.DataFrame({"id": ["tag_" + slug(t) for t in etiquetas], "name": etiquetas}) \
    .to_csv(ODOO / "00_etiquetas.csv", index=False, encoding="utf-8")
deptos = sorted(carga.departamento.unique())
pd.DataFrame({"id": ["dep_" + slug(d) for d in deptos], "name": deptos}) \
    .to_csv(ODOO / "01_departamentos.csv", index=False, encoding="utf-8")
puestos = carga.groupby("puesto").departamento.agg(lambda s: s.mode()[0]).reset_index()
pd.DataFrame({"id": "job_" + puestos.puesto.map(slug), "name": puestos.puesto,
              "department_id/id": "dep_" + puestos.departamento.map(slug)}) \
    .to_csv(ODOO / "02_puestos.csv", index=False, encoding="utf-8")


def tags(x) -> str:
    t = ["tag_" + slug(x.tipo_personal)] if x.tipo_personal else []
    if x.turno:
        t.append("tag_" + slug(x.turno if x.turno == "Administrativo" else "Turno " + x.turno))
    return ",".join(t)


pd.DataFrame({
    "id": "emp_" + carga.num_empleado.astype(str),
    "name": carga.nombre_completo,
    "job_id/id": "job_" + carga.puesto.map(slug),
    "job_title": carga.puesto,
    "department_id/id": "dep_" + carga.departamento.map(slug),
    "work_email": carga.correo.where(carga.correo.str.fullmatch(r"[^@\s]+@[^@\s]+\.[a-z]{2,}"), ""),
    "gender": carga.sexo.map({"H": "male", "M": "female"}),
    "birthday": carga.fecha_nacimiento.astype(str),
    "identification_id": carga.curp,
    "ssnid": carga.nss,
    "barcode": carga.num_empleado.astype(str),
    "category_ids/id": carga.apply(tags, axis=1),
}).to_csv(ODOO / "03_empleados.csv", index=False, encoding="utf-8")
con_jefe = carga[carga.jefe_directo.isin(carga.index)]
pd.DataFrame({"id": "emp_" + con_jefe.num_empleado.astype(str),
              "parent_id/id": "emp_" + con_jefe.jefe_directo.astype(int).astype(str)}) \
    .to_csv(ODOO / "04_jefes.csv", index=False, encoding="utf-8")
lider = {"Dirección": "Gerente de planta", "Seguridad e Higiene": "Coordinador de seguridad e higiene",
         "Compras": "Gerente de finanzas"}
gerentes = []
for d in deptos:
    puesto = lider.get(d) or next((p for p in carga[carga.departamento == d].puesto.unique() if p.startswith("Gerente")), None)
    quien = carga[carga.puesto == puesto]
    if puesto and len(quien):
        gerentes.append({"id": "dep_" + slug(d), "manager_id/id": "emp_" + str(quien.num_empleado.iloc[0])})
pd.DataFrame(gerentes).to_csv(ODOO / "05_gerentes_departamento.csv", index=False, encoding="utf-8")

# ---------------------------------------------------------------- 7. Reporte de calidad
def pct(serie) -> float:
    return round(100 * serie.mean(), 1)


act_raw = raw[raw.ESTATUS.map(clave_texto).isin(["activo", "a"])]
act_cl = cl[cl.activo]
metricas = [
    ("CURP válida (estructura + dígito verificador)", pct(act_raw.CURP.map(curp_valida)), pct(act_cl.curp.map(curp_valida))),
    ("RFC válido y congruente con la CURP", pct(act_raw.apply(lambda r: bool(RE_RFC.match(r.RFC)) and r.RFC[:10] == r.CURP[:10], axis=1)),
     pct(act_cl.apply(lambda r: bool(RE_RFC.match(r.rfc)) and r.rfc[:10] == r.curp[:10], axis=1))),
    ("NSS válido (11 dígitos + verificador)", pct(act_raw.NSS.map(nss_valido)), pct(act_cl.nss.map(nss_valido))),
    ("Fechas en un solo formato", pct(act_raw.FECHA_INGRESO.map(lambda s: bool(FMT_OFICIAL.match(s)))), pct(act_cl.fecha_ingreso.notna())),
    ("Sexo en catálogo (H/M)", pct(act_raw.SEXO.isin(["H", "M"])), pct(act_cl.sexo.isin(["H", "M"]))),
    ("Puesto en catálogo", pct(act_raw.PUESTO.isin(tab.puesto)), pct(act_cl.puesto.isin(tab.puesto))),
    ("Departamento en catálogo", pct(act_raw.DEPARTAMENTO.isin(DEPTOS)), pct(act_cl.departamento.isin(DEPTOS))),
    ("Salario numérico", pct(act_raw.SALARIO_DIARIO.map(es_numero)), pct(act_cl.salario_diario.notna())),
    ("Estatus en catálogo", pct(act_raw.ESTATUS.isin(["Activo", "Baja"])), pct(act_cl.estatus.isin(["Activo", "Baja"]))),
]
resumen = (bit.groupby(["severidad", "regla", "accion"]).size().reset_index(name="casos")
           .assign(o=lambda d: d.severidad.map(ORDEN_SEV)).sort_values(["o", "casos"], ascending=[True, False]))
limpios = int((act_cl.problemas_abiertos == 0).sum())
criticos = cola[cola.severidad == "Crítico"]

lineas = [
    "# Reporte de calidad de datos: HRIS legado",
    "",
    f"Fecha de corte: {CORTE} · Generado por `scripts/02_limpiar_validar.py` · Datos simulados",
    "",
    "## Resumen",
    "",
    f"- Registros en el extracto: **{n_extracto}** ({int(exactos.sum())} renglones duplicados eliminados)",
    f"- Empleados activos: **{len(act_cl)}** · bajas registradas desde 2024: **{int((~cl.activo).sum())}**",
    f"- Hallazgos: **{len(bit)}** · corregidos automáticamente: **{len(bit) - len(cola)}** · "
    f"pendientes de revisión: **{len(cola)}** (críticos: **{len(criticos)}**)",
    f"- Correcciones de formato masivas: **{sum(formato.values())}** valores normalizados",
    f"- Activos sin ningún pendiente: **{limpios} de {len(act_cl)} ({round(100 * limpios / len(act_cl), 1)} %)**",
    "",
    "## Calidad por campo, empleados activos (antes → después)",
    "",
    "| Campo | Antes | Después |",
    "|---|---:|---:|",
    *[f"| {c} | {a} % | {d} % |" for c, a, d in metricas],
    "",
    "## Hallazgos por regla",
    "",
    "| Severidad | Regla | Acción | Casos |",
    "|---|---|---|---:|",
    *[f"| {x.severidad} | {x.regla} | {x.accion} | {x.casos} |" for x in resumen.itertuples()],
    "",
    "## Correcciones de formato (no se listan una por una)",
    "",
    "| Campo | Valores normalizados |",
    "|---|---:|",
    *[f"| {k} | {v} |" for k, v in formato.most_common()],
    "",
    "## Checador y horas extra",
    "",
    f"- Registros del checador: {n_inc} → {len(inc)} válidos",
    f"- Semanas con horas extra: {len(he)} · semanas con más de 9 h (se pagan triples, art. 68 LFT): {n_he_triples}",
    "",
    "## Carga al HRIS (Odoo)",
    "",
    f"- Empleados listos para cargar: **{len(carga)}** (se excluyen duplicados y bajas)",
    f"- Relaciones jefe-colaborador: {len(con_jefe)} · departamentos: {len(deptos)} · puestos: {len(puestos)}",
]
REPORTES.mkdir(exist_ok=True)
(REPORTES / "reporte_calidad_datos.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")

print("\n".join(lineas[4:12]))
print(f"\nArchivos: {LIMPIO}, {ODOO}, {REPORTES}")
