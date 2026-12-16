"""
01_generar_datos.py
Genera los extractos SIMULADOS del sistema legado de RR.HH. de una planta ficticia
de mangueras automotrices en Querétaro ("Mangueras Industriales del Bajío").

Todos los datos son inventados. Los errores se inyectan a propósito para imitar
fallas reales de un HRIS mal mantenido: capturas a mano, Excel que se come ceros,
catálogos sin control, bajas que nadie aplicó, etc.

Uso:  python scripts/01_generar_datos.py
Salida: datos/crudo/
"""
from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from reglas_mx import digito_curp, luhn_digito, sin_acentos

SEMILLA = 2026
R = random.Random(SEMILLA)
CORTE = date(2026, 11, 30)              # fecha del extracto
INICIO_HISTORIAL = date(2024, 1, 1)     # el sistema legado conserva bajas desde aquí
INICIO_INCIDENCIAS = date(2025, 1, 1)
RAIZ = Path(__file__).resolve().parents[1]
CRUDO = RAIZ / "datos" / "crudo"
DOMINIO = "manguerasbajio.example"
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
MESES_LARGOS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
                "septiembre", "octubre", "noviembre", "diciembre"]

NOMBRES_H = ["José Luis", "Juan Carlos", "Miguel Ángel", "Luis", "Jorge", "Alejandro", "Carlos",
             "Francisco", "Daniel", "Eduardo", "Fernando", "Ricardo", "Roberto", "Javier", "Sergio",
             "Arturo", "Héctor", "Raúl", "Omar", "Iván", "Diego", "Emmanuel", "Ángel", "Brandon",
             "Kevin", "Jesús", "Martín", "Óscar", "Alberto", "Gerardo"]
NOMBRES_M = ["María Guadalupe", "María Fernanda", "Ana Karen", "Guadalupe", "Patricia", "Verónica",
             "Alejandra", "Gabriela", "Claudia", "Adriana", "Leticia", "Mariana", "Daniela", "Karla",
             "Diana", "Rosa María", "Norma", "Yolanda", "Brenda", "Jazmín", "Itzel", "Fernanda",
             "Paola", "Lizbeth", "Araceli", "Silvia", "Laura", "Elizabeth", "Andrea", "Sofía"]
APELLIDOS = ["Hernández", "García", "Martínez", "López", "González", "Pérez", "Rodríguez", "Sánchez",
             "Ramírez", "Cruz", "Flores", "Gómez", "Morales", "Vázquez", "Reyes", "Jiménez", "Torres",
             "Díaz", "Gutiérrez", "Ruiz", "Mendoza", "Aguilar", "Ortiz", "Moreno", "Castillo", "Romero",
             "Álvarez", "Méndez", "Chávez", "Rivera", "Juárez", "Ramos", "Domínguez", "Herrera",
             "Medina", "Castro", "Vargas", "Guzmán", "Velázquez", "Muñoz", "Rojas", "Contreras",
             "Salazar", "Luna", "Ortega", "Cervantes", "Ríos", "Ibarra", "Olvera", "Reséndiz",
             "Nieves", "Trejo", "Ugalde", "Montes"]
ESTADOS = [("QT", 45), ("GT", 20), ("MN", 7), ("HG", 5), ("SP", 5), ("DF", 5), ("MC", 5),
           ("VZ", 4), ("GR", 2), ("OC", 2)]
TURNOS = ["Primero", "Segundo", "Tercero"]


# ---------------------------------------------------------------- Plazas
@dataclass
class Plaza:
    id: str
    puesto: str
    depto: str
    area: str
    nivel: str
    personal: str
    smin: float
    smax: float
    turno: str
    rotacion: float          # tasa anual de salida
    jefe: str | None         # id de la plaza del jefe
    p_mujer: float


PLAZAS: list[Plaza] = []


def agregar(pref, n, puesto, depto, area, nivel, personal, smin, smax, rot, jefe, p_mujer, turnos=True):
    for i in range(n):
        turno = TURNOS[i % 3] if turnos else "Administrativo"
        j = jefe[turno] if isinstance(jefe, dict) else jefe
        PLAZAS.append(Plaza(f"{pref}{i + 1:03d}", puesto, depto, area, nivel, personal,
                            smin, smax, turno, rot, j, p_mujer))


agregar("GP", 1, "Gerente de planta", "Dirección", "", "N7", "Confianza", 3200, 4300, 0.06, None, 0.3, False)
for pref, puesto, depto in [("GPR", "Gerente de producción", "Producción"),
                            ("GCA", "Gerente de calidad", "Calidad"),
                            ("GMA", "Gerente de mantenimiento", "Mantenimiento"),
                            ("GLO", "Gerente de logística", "Almacén y Logística"),
                            ("GRH", "Gerente de recursos humanos", "Recursos Humanos"),
                            ("GFI", "Gerente de finanzas", "Finanzas"),
                            ("GIN", "Gerente de ingeniería", "Ingeniería")]:
    agregar(pref, 1, puesto, depto, "", "N6", "Confianza", 1800, 2600, 0.08, "GP001", 0.35, False)
agregar("EHS", 1, "Coordinador de seguridad e higiene", "Seguridad e Higiene", "", "N5", "Confianza",
        900, 1250, 0.12, "GP001", 0.4, False)
SUP = {}
for area, pref in [("Extrusión", "SEX"), ("Ensamble", "SEN")]:
    agregar(pref, 3, "Supervisor de producción", "Producción", area, "N4", "Confianza", 780, 1050, 0.12, "GPR001", 0.3)
    SUP[area] = {TURNOS[i]: f"{pref}{i + 1:03d}" for i in range(3)}
agregar("OEX", 66, "Operador de producción", "Producción", "Extrusión", "N1", "Sindicalizado", 330, 430, 0.55, SUP["Extrusión"], 0.25)
agregar("OEN", 84, "Operador de producción", "Producción", "Ensamble", "N1", "Sindicalizado", 330, 430, 0.55, SUP["Ensamble"], 0.6)
agregar("SPX", 18, "Operador especializado", "Producción", "Extrusión", "N2", "Sindicalizado", 420, 540, 0.25, SUP["Extrusión"], 0.2)
agregar("SPN", 12, "Operador especializado", "Producción", "Ensamble", "N2", "Sindicalizado", 420, 540, 0.25, SUP["Ensamble"], 0.5)
agregar("INS", 15, "Inspector de calidad", "Calidad", "", "N2", "Sindicalizado", 410, 520, 0.25, "GCA001", 0.55)
agregar("ICA", 4, "Ingeniero de calidad", "Calidad", "", "N5", "Confianza", 950, 1350, 0.15, "GCA001", 0.45, False)
agregar("TMA", 12, "Técnico de mantenimiento", "Mantenimiento", "", "N3", "Sindicalizado", 540, 760, 0.18, "GMA001", 0.08)
agregar("ALM", 9, "Almacenista", "Almacén y Logística", "", "N1", "Sindicalizado", 340, 430, 0.35, "GLO001", 0.3)
agregar("MON", 6, "Montacarguista", "Almacén y Logística", "", "N2", "Sindicalizado", 390, 480, 0.25, "GLO001", 0.1)
agregar("PLA", 2, "Planeador de producción", "Almacén y Logística", "", "N4", "Confianza", 700, 950, 0.15, "GLO001", 0.5, False)
agregar("IPR", 6, "Ingeniero de procesos", "Ingeniería", "", "N5", "Confianza", 950, 1350, 0.15, "GIN001", 0.3, False)
agregar("ARH", 2, "Analista de recursos humanos", "Recursos Humanos", "", "N4", "Confianza", 600, 850, 0.15, "GRH001", 0.7, False)
agregar("ANO", 1, "Analista de nómina", "Recursos Humanos", "", "N4", "Confianza", 650, 900, 0.12, "GRH001", 0.6, False)
agregar("AUX", 1, "Auxiliar de recursos humanos", "Recursos Humanos", "", "N3", "Confianza", 450, 600, 0.2, "GRH001", 0.7, False)
agregar("ACO", 2, "Analista contable", "Finanzas", "", "N4", "Confianza", 650, 900, 0.12, "GFI001", 0.55, False)
agregar("COM", 2, "Comprador", "Compras", "", "N4", "Confianza", 650, 920, 0.12, "GFI001", 0.45, False)
PLAZA_POR_ID = {p.id: p for p in PLAZAS}


# ---------------------------------------------------------------- Personas
def fecha_aleatoria(a: date, b: date) -> date:
    return a + timedelta(days=R.randint(0, (b - a).days))


def construir_curp(nombre: str, ap_p: str, ap_m: str, nac: date, sexo: str, estado: str) -> str:
    def norm(s):
        return sin_acentos(s.upper().replace("Ñ", "X"))

    nombres = norm(nombre).split()
    n = nombres[1] if len(nombres) > 1 and nombres[0] in ("MARIA", "MA", "JOSE", "J") else nombres[0]
    p, m = norm(ap_p), norm(ap_m)
    vocal = next((c for c in p[1:] if c in "AEIOU"), "X")

    def consonante(s):
        return next((c for c in s[1:] if c.isalpha() and c not in "AEIOU"), "X")

    homo = str(R.randint(0, 9)) if nac.year < 2000 else chr(65 + R.randint(0, 25))
    base = p[0] + vocal + m[0] + n[0] + nac.strftime("%y%m%d") + sexo + estado \
        + consonante(p) + consonante(m) + consonante(n) + homo
    return base + digito_curp(base)


def construir_nss(nac: date) -> str:
    sub = R.choice(["01", "03", "05", "07", "08", "11", "12", "14", "20", "21", "35", "38", "47", "82", "92"])
    alta = (nac.year + 18 + R.randint(0, 4)) % 100
    payload = f"{sub}{alta:02d}{nac.year % 100:02d}{R.randint(0, 9999):04d}"
    return payload + luhn_digito(payload)


EDADES = {"N1": (18, 42), "N2": (20, 48), "N3": (22, 50), "N4": (24, 50), "N5": (25, 50),
          "N6": (33, 55), "N7": (38, 56)}


def nueva_persona(p: Plaza, ingreso: date) -> dict:
    mujer = R.random() < p.p_mujer
    sexo = "M" if mujer else "H"
    nombre = R.choice(NOMBRES_M if mujer else NOMBRES_H)
    ap_p, ap_m = R.choice(APELLIDOS), R.choice(APELLIDOS)
    lo, hi = EDADES[p.nivel]
    nac = ingreso - timedelta(days=R.randint(lo, hi) * 365 + R.randint(5, 360))
    if (CORTE - nac).days > 62 * 365:                     # nadie sigue en planta pasados los 62
        nac = CORTE - timedelta(days=R.randint(50, 61) * 365 + R.randint(5, 360))
    estado = R.choices([e for e, _ in ESTADOS], [w for _, w in ESTADOS])[0]
    curp = construir_curp(nombre, ap_p, ap_m, nac, sexo, estado)
    homoclave = "".join(R.choice("ABCDEFGHJKLMNPRSTUVWXYZ123456789") for _ in range(2)) + str(R.randint(0, 9))
    return {"nombre": nombre, "ap_p": ap_p, "ap_m": ap_m, "sexo": sexo, "nac": nac,
            "curp": curp, "rfc": curp[:10] + homoclave, "nss": construir_nss(nac)}


# ---------------------------------------------------------------- Estancias (ocupación de plazas)
@dataclass
class Estancia:
    plaza: Plaza
    ingreso: date
    baja: date | None
    motivo: str = ""
    num: int = 0
    persona: dict | None = None
    recontratado: bool = False


def lunes_siguiente(d: date) -> date:
    return d + timedelta(days=(7 - d.weekday()) % 7)


def dias_estancia(p: Plaza) -> int:
    if p.nivel in ("N1", "N2") and R.random() < 0.22:   # bajas tempranas, típicas en manufactura
        return R.randint(3, 89)
    return int(R.expovariate(p.rotacion) * 365) + 20


def motivo_baja(e: Estancia) -> str:
    dur = (e.baja - e.ingreso).days
    turnista = e.plaza.turno != "Administrativo"
    operativo = e.plaza.nivel in ("N1", "N2")
    if dur < 90:
        ops = [("Abandono de empleo", 45), ("Término de contrato", 30),
               ("Renuncia voluntaria - motivos personales", 25)]
    else:
        ops = [("Renuncia voluntaria - mejor oferta", 30), ("Renuncia voluntaria - motivos personales", 20),
               ("Renuncia voluntaria - horario o turno", 15 if turnista else 0),
               ("Abandono de empleo", 10 if turnista else 1), ("Rescisión (art. 47 LFT)", 10),
               ("Término de contrato", 5 if operativo else 0), ("Despido por reestructura", 5)]
    return R.choices([m for m, _ in ops], [w for _, w in ops])[0]


estancias: list[Estancia] = []
for p in PLAZAS:
    if p.nivel == "N1" and R.random() < 0.12:          # líneas nuevas: la planta creció
        t = fecha_aleatoria(date(2024, 6, 1), date(2026, 6, 30))
    else:
        t = fecha_aleatoria(date(2008, 3, 1), date(2022, 12, 31))
    t = lunes_siguiente(t)
    while t <= CORTE:
        fin = t + timedelta(days=dias_estancia(p))
        e = Estancia(p, t, fin if fin <= CORTE else None)
        if e.baja:
            e.motivo = motivo_baja(e)
        estancias.append(e)
        if e.baja is None:
            break
        t = lunes_siguiente(e.baja + timedelta(days=R.randint(5, 35)))

estancias.sort(key=lambda e: (e.ingreso, e.plaza.id))
usados: set[int] = set()
for i, e in enumerate(estancias):
    e.num = 1001 + i
    if e.plaza.nivel in ("N1", "N2") and R.random() < 0.05:
        pool = [x for x in estancias[:i]
                if x.baja and x.baja >= INICIO_HISTORIAL and x.baja <= e.ingreso - timedelta(days=30)
                and x.motivo.startswith("Renuncia") and x.num not in usados and x.plaza.nivel in ("N1", "N2")]
        if pool:
            x = R.choice(pool)
            usados.add(x.num)
            e.persona, e.recontratado = x.persona, True
    if e.persona is None:
        e.persona = nueva_persona(e.plaza, e.ingreso)

POR_PLAZA: dict[str, list[Estancia]] = {}
for e in estancias:
    POR_PLAZA.setdefault(e.plaza.id, []).append(e)


def ocupante(plaza_id: str | None, ref: date) -> Estancia | None:
    """Último ocupante de una plaza a una fecha (si la plaza está vacante, el sistema sigue apuntando al anterior)."""
    if plaza_id is None:
        return None
    cand = [x for x in POR_PLAZA[plaza_id] if x.ingreso <= ref]
    return cand[-1] if cand else None


vigentes = [e for e in estancias if e.baja is None or e.baja >= INICIO_HISTORIAL]


# ---------------------------------------------------------------- "Ensuciar" como un sistema real
def fecha_sucia(d: date | None) -> str:
    if d is None:
        return ""
    x = R.random()
    if x < 0.76:
        return d.strftime("%d/%m/%Y")
    if x < 0.86:
        return d.isoformat()
    if x < 0.93:
        return f"{d.day:02d}-{MESES[d.month - 1]}-{d.year % 100:02d}"
    return str((d - date(1899, 12, 30)).days)            # número de serie de Excel


def estilo_nombre():
    x = R.random()
    if x < 0.6:
        return lambda s: sin_acentos(s).upper()
    if x < 0.9:
        return lambda s: s
    return R.choice([lambda s: s.lower(), lambda s: "  " + s, lambda s: s + " ", lambda s: s.replace(" ", "  ")])


PUESTO_VAR = {
    "Operador de producción": ["OPERADOR DE PRODUCCION", "Operador Prod.", "OP. PRODUCCION", "operador produccion"],
    "Operador especializado": ["OPERADOR ESPECIALIZADO", "Op. Especializado", "OPERADOR ESP."],
    "Inspector de calidad": ["INSPECTOR CALIDAD", "Insp. Calidad", "INSPECTOR DE CALIDAD"],
    "Técnico de mantenimiento": ["TECNICO MANTENIMIENTO", "Tec. Mantto.", "TÉCNICO DE MANTTO"],
    "Montacarguista": ["MONTACARGUISTA", "Op. Montacargas"],
    "Supervisor de producción": ["SUPERVISOR PRODUCCION", "Sup. Producción"],
    "Analista de recursos humanos": ["ANALISTA RH", "Analista de RRHH"],
}
DEPTO_VAR = {
    "Producción": ["PRODUCCION", "Prod.", "Produccion"],
    "Calidad": ["CALIDAD", "Calidad "],
    "Mantenimiento": ["MANTENIMIENTO", "Mantto."],
    "Almacén y Logística": ["ALMACEN", "Logistica", "ALMACEN Y LOGISTICA"],
    "Recursos Humanos": ["RRHH", "RH", "RECURSOS HUMANOS"],
    "Seguridad e Higiene": ["EHS", "SEGURIDAD E HIGIENE"],
    "Ingeniería": ["INGENIERIA"],
    "Finanzas": ["FINANZAS", "Contabilidad"],
    "Compras": ["COMPRAS"],
    "Dirección": ["DIRECCION", "Gerencia de Planta"],
}
TURNO_VAR = {"Primero": ["PRIMERO", "1", "1ER TURNO", "1ro"], "Segundo": ["SEGUNDO", "2", "2DO TURNO"],
             "Tercero": ["TERCERO", "3", "3ER TURNO"], "Administrativo": ["ADMINISTRATIVO", "Adm."]}


def variante(valor: str, tabla: dict, p: float) -> str:
    if R.random() < p:
        return R.choice(tabla.get(valor, [sin_acentos(valor).upper()]))
    return valor


def salario(e: Estancia, ref: date) -> float:
    p = e.plaza
    antig = (ref - e.ingreso).days / 365
    pos = min(1.0, antig / 8) * 0.7 + R.random() * 0.3
    s = (p.smin + (p.smax - p.smin) * pos) * {2024: 0.84, 2025: 0.92}.get(ref.year, 1.0)
    return round(s, 2)


def tipo_contrato(e: Estancia, ref: date) -> str:
    antig = (ref - e.ingreso).days
    if e.baja is None and antig < 30:
        return "Periodo de prueba"
    if e.plaza.nivel in ("N1", "N2") and (antig < 180 or e.motivo == "Término de contrato"):
        return "Tiempo determinado"
    return "Tiempo indeterminado"


def correo(per: dict) -> str:
    n = sin_acentos(per["nombre"].split()[0]).lower()
    a = sin_acentos(per["ap_p"]).lower()
    return f"{n}.{a}@{DOMINIO}"


def cambiar_un_caracter(s: str, desde: int, hasta: int) -> str:
    i = R.randint(desde, hasta)
    nuevo = R.choice([c for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789" if c != s[i]])
    return s[:i] + nuevo + s[i + 1:]


filas, meta = [], []
for e in vigentes:
    per, p = e.persona, e.plaza
    ref = e.baja or CORTE
    est = estilo_nombre()
    jefe = ocupante(p.jefe, ref)
    sexo = {"H": R.choices(["H", "HOMBRE", "Masculino", "M"], [70, 15, 13, 2])[0],
            "M": R.choices(["M", "MUJER", "Femenino", "F"], [70, 12, 10, 8])[0]}[per["sexo"]]
    curp = per["curp"]
    x = R.random()
    if x < 0.02:
        curp = ""
    elif x < 0.045:
        curp = cambiar_un_caracter(curp, 4, 16)
    elif x < 0.055:
        curp = curp[:17]
    elif x < 0.085:
        curp = " " + curp.lower()
    rfc = per["rfc"]
    x = R.random()
    if x < 0.02:
        rfc = ""
    elif x < 0.04:
        rfc = cambiar_un_caracter(rfc, 0, 9)
    elif x < 0.07:
        rfc = rfc.lower() + " "
    x = R.random()
    if x < 0.80:
        nss = int(per["nss"])                      # Excel lo guardó como número: adiós al cero inicial
    elif x < 0.92:
        nss = per["nss"]
    elif x < 0.95:
        n = per["nss"]
        nss = f"{n[:2]}-{n[2:4]}-{n[4:6]}-{n[6:10]}-{n[10]}"
    elif x < 0.965:
        nss = ""
    else:
        n = per["nss"]
        i = R.randint(2, 9)
        nss = n[:i] + str((int(n[i]) + R.randint(1, 8)) % 10) + n[i + 1:]
    sal = salario(e, ref)
    filas.append({
        "NUM_EMP": e.num,
        "APELLIDO_PATERNO": est(per["ap_p"]),
        "APELLIDO_MATERNO": est(per["ap_m"]),
        "NOMBRE": est(per["nombre"]),
        "SEXO": "" if R.random() < 0.02 else sexo,
        "FECHA_NAC": fecha_sucia(per["nac"]),
        "CURP": curp,
        "RFC": rfc,
        "NSS": nss,
        "FECHA_INGRESO": fecha_sucia(e.ingreso),
        "PUESTO": variante(p.puesto, PUESTO_VAR, 0.35),
        "DEPARTAMENTO": variante(p.depto, DEPTO_VAR, 0.30),
        "AREA": "" if (p.area and R.random() < 0.03) else p.area,
        "TURNO": "" if (p.turno != "Administrativo" and R.random() < 0.02) else variante(p.turno, TURNO_VAR, 0.5),
        "TIPO_PERSONAL": R.choice({"Sindicalizado": ["SINDICALIZADO", "Sindicalizado", "SIND."],
                                   "Confianza": ["CONFIANZA", "Confianza", "Conf."]}[p.personal]),
        "TIPO_CONTRATO": variante(tipo_contrato(e, ref), {}, 0.4),
        "SALARIO_DIARIO": f"${sal:,.2f}" if R.random() < 0.10 else sal,
        "JEFE_DIRECTO": jefe.num if jefe else "",
        "CORREO": correo(per) if p.personal == "Confianza" else "",
        "ESTATUS": R.choice(["BAJA", "Baja", "B", "INACTIVO"]) if e.baja else R.choice(["ACTIVO", "Activo", "A"]),
        "FECHA_BAJA": fecha_sucia(e.baja),
        "MOTIVO_BAJA": e.motivo,
    })
    meta.append(e)

df = pd.DataFrame(filas)
activos = [i for i, e in enumerate(meta) if e.baja is None]
bajas = [i for i, e in enumerate(meta) if e.baja is not None]

# Errores dirigidos (los que más duelen en la vida real)
for i in R.sample([i for i in activos if meta[i].plaza.nivel == "N1"], 8):
    df.at[i, "SALARIO_DIARIO"] = 278.80 if R.random() < 0.75 else 300.00       # no se aplicó el aumento 2026
for i in R.sample(bajas, max(1, len(bajas) // 50)):
    df.at[i, "FECHA_BAJA"] = ""                                                 # baja sin fecha
for i in R.sample([i for i in bajas if meta[i].baja >= date(2026, 10, 1)], 4):
    df.at[i, "ESTATUS"] = "ACTIVO"                                              # baja no aplicada
for i in R.sample(bajas, 3):
    df.at[i, "FECHA_INGRESO"], df.at[i, "FECHA_BAJA"] = df.at[i, "FECHA_BAJA"], df.at[i, "FECHA_INGRESO"]
for i in R.sample([i for i in activos if meta[i].plaza.jefe], int(len(activos) * 0.03)):
    previos = [x for x in POR_PLAZA[meta[i].plaza.jefe] if x.baja and x.baja < CORTE]
    if previos:
        df.at[i, "JEFE_DIRECTO"] = previos[-1].num                              # organigrama sin actualizar
nums = set(df["NUM_EMP"])
for i in R.sample(activos, 2):
    df.at[i, "JEFE_DIRECTO"] = R.choice([n for n in range(90000, 99999) if n not in nums])
for i in R.sample(activos, 6):
    if df.at[i, "CORREO"]:
        df.at[i, "CORREO"] = df.at[i, "CORREO"].replace("@", " ")

# Duplicados: misma persona capturada dos veces con otro número, y renglones repetidos
extra = []
siguiente = max(nums) + 1
for i in R.sample(activos, 3):
    fila = df.loc[i].to_dict()
    fila["NUM_EMP"] = siguiente
    siguiente += 1
    for c in ("APELLIDO_PATERNO", "APELLIDO_MATERNO", "NOMBRE"):
        fila[c] = sin_acentos(str(fila[c])).upper().strip()
    extra.append(fila)
for i in R.sample(range(len(df)), 4):
    extra.append(df.loc[i].to_dict())
df = pd.concat([df, pd.DataFrame(extra)], ignore_index=True).sort_values("NUM_EMP", kind="stable")


# ---------------------------------------------------------------- Checador: incidencias diarias
def feriados(anio: int) -> set[date]:
    def lunes_n(mes, n):
        d = date(anio, mes, 1)
        d += timedelta(days=(7 - d.weekday()) % 7)
        return d + timedelta(weeks=n - 1)
    return {date(anio, 1, 1), lunes_n(2, 1), lunes_n(3, 3), date(anio, 5, 1), date(anio, 9, 16),
            lunes_n(11, 3), date(anio, 12, 25)}


FERIADOS = feriados(2025) | feriados(2026) | feriados(2027)


def laborable(d: date) -> bool:
    return d.weekday() < 6 and d not in FERIADOS          # la planta trabaja de lunes a sábado


DESC = {"FI": "Falta injustificada", "RT": "Retardo", "IEG": "Incapacidad enfermedad general",
        "IRT": "Incapacidad riesgo de trabajo", "IMT": "Incapacidad maternidad", "PCG": "Permiso con goce",
        "PSG": "Permiso sin goce", "VAC": "Vacaciones"}
incid = []
folio = 0


def folio_imss() -> str:
    if R.random() < 0.08:
        return ""
    return "".join(R.choice("ABCDEFGHJKLMNPRSTUVWXYZ") for _ in range(2)) + str(R.randint(100000, 999999))


for e in vigentes:
    ini, fin = max(e.ingreso, INICIO_INCIDENCIAS), min(e.baja or CORTE, CORTE)
    if fin < ini:
        continue
    dias = [ini + timedelta(days=k) for k in range((fin - ini).days + 1)]
    dias = [d for d in dias if laborable(d)]
    if not dias:
        continue
    p = e.plaza
    turnista = p.turno != "Administrativo"
    base_fi = 0.011 if p.nivel == "N1" else 0.006 if p.personal == "Sindicalizado" else 0.0015
    propension = R.lognormvariate(0, 0.6)                 # hay personas más faltistas que otras
    se_va = e.baja is not None and (e.motivo.startswith("Renuncia") or e.motivo == "Abandono de empleo")
    pre_salida = set(dias[-40:]) if se_va else set()
    ocupado: set[date] = set()

    def bloque(i0: int, clave: str, n: int, minutos: int = 0, desc: str | None = None):
        global folio
        folio += 1
        fimss = folio_imss() if clave in ("IEG", "IRT", "IMT") else ""
        for d in dias[i0:i0 + n]:
            if d in ocupado:
                break
            ocupado.add(d)
            incid.append({"FOLIO": f"INC-{folio:06d}", "NUM_EMP": e.num, "FECHA": d.isoformat(), "CLAVE": clave,
                          "DESCRIPCION": desc or DESC[clave], "MINUTOS": minutos or "", "FOLIO_INCAPACIDAD": fimss})

    if e.motivo == "Abandono de empleo":                  # +3 faltas en 30 días (art. 47 fr. X)
        k = R.randint(4, 6)
        for j in range(max(0, len(dias) - k), len(dias)):
            bloque(j, "FI", 1)
    for i, d in enumerate(dias):
        if d in ocupado:
            continue
        f = base_fi * propension * (1.7 if d.weekday() == 0 else 1) * (1.6 if d in pre_salida else 1) \
            * (1.3 if d.month == 12 else 1)
        cortes = [("FI", f), ("RT", 0.03 * propension if turnista else 0.008), ("IEG", 0.0018),
                  ("IRT", 0.0001 if turnista else 0), ("PSG", 0.001), ("PCG", 0.0005),
                  ("VAC", 0.0035 * (2 if d.month == 12 else 1)),
                  ("IMT", 0.00006 if e.persona["sexo"] == "M" and (d - e.persona["nac"]).days < 42 * 365 else 0)]
        r, acum = R.random(), 0.0
        for clave, prob in cortes:
            acum += prob
            if r < acum:
                if clave == "FI":
                    bloque(i, "FI", 1)
                elif clave == "RT":
                    bloque(i, "RT", 1, minutos=R.choices([5, 7, 10, 15, 20, 30, 45, 60], [20, 15, 20, 15, 10, 10, 6, 4])[0])
                elif clave == "IEG":
                    bloque(i, "IEG", R.choice([1, 2, 3, 3, 3, 4, 5, 6, 7, 7, 12, 24]))
                elif clave == "IRT":
                    bloque(i, "IRT", R.randint(3, 25))
                elif clave == "PSG":
                    bloque(i, "PSG", R.randint(1, 2))
                elif clave == "PCG":
                    if e.persona["sexo"] == "H" and R.random() < 0.3:
                        bloque(i, "PCG", 5, desc="Permiso de paternidad (art. 132 fr. XXVII Bis)")
                    else:
                        bloque(i, "PCG", R.randint(1, 2))
                elif clave == "VAC":
                    bloque(i, "VAC", R.randint(2, 6))
                elif clave == "IMT":
                    bloque(i, "IMT", 72)
                break

inc = pd.DataFrame(incid)
# Basura típica del checador: doble registro, empleados inexistentes, registros después de la baja
dup = inc.sample(frac=0.01, random_state=SEMILLA)
fantasmas = inc.sample(6, random_state=SEMILLA + 1).assign(NUM_EMP=[99001, 99002, 10, 1, 99001, 77777])
tardias = []
for e in R.sample([e for e in vigentes if e.baja and e.baja >= INICIO_INCIDENCIAS], 6):
    d = e.baja + timedelta(days=R.randint(2, 6))
    folio += 1
    tardias.append({"FOLIO": f"INC-{folio:06d}", "NUM_EMP": e.num, "FECHA": d.isoformat(), "CLAVE": "FI",
                    "DESCRIPCION": DESC["FI"], "MINUTOS": "", "FOLIO_INCAPACIDAD": ""})
inc = pd.concat([inc, dup, fantasmas, pd.DataFrame(tardias)], ignore_index=True).sort_values(["FECHA", "NUM_EMP"])

# ---------------------------------------------------------------- Horas extra semanales
he = []
for e in vigentes:
    p = e.plaza
    if p.turno == "Administrativo" or p.personal != "Sindicalizado":
        continue
    semana = lunes_siguiente(max(e.ingreso, INICIO_INCIDENCIAS))
    fin = min(e.baja or CORTE, CORTE)
    while semana + timedelta(days=5) <= fin:
        pico = semana.month in (3, 4, 9, 10, 11)
        if R.random() < (0.5 if pico else 0.3):
            horas = R.choices(range(1, 16), [6, 8, 10, 10, 9, 9, 7, 5, 4, 3, 3, 2, 1, 1, 1])[0]
            he.append({"SEMANA_INICIO": semana.isoformat(), "NUM_EMP": e.num, "HORAS_EXTRA": horas})
        semana += timedelta(days=7)
he = pd.DataFrame(he)

# ---------------------------------------------------------------- Tabulador 2026
tab = (pd.DataFrame([{"PUESTO": p.puesto, "NIVEL": p.nivel, "TIPO_PERSONAL": p.personal,
                      "SALARIO_MIN": p.smin, "SALARIO_MAX": p.smax} for p in PLAZAS])
       .drop_duplicates("PUESTO").sort_values(["NIVEL", "PUESTO"]))
tab.insert(4, "SALARIO_MEDIO", (tab["SALARIO_MIN"] + tab["SALARIO_MAX"]) / 2)

# ---------------------------------------------------------------- Solicitudes de vacaciones en papel (capturadas a mano)
def dia_n_laborable(inicio: date, n: int) -> date:
    d, cuenta = inicio, 0
    while True:
        if laborable(d):
            cuenta += 1
            if cuenta == n:
                return d
        d += timedelta(days=1)


def fecha_texto(d: date) -> str:
    return R.choice([d.strftime("%d/%m/%Y"), d.strftime("%d/%m/%y"), f"{d.day} {MESES[d.month - 1]}",
                     f"{d.day} de {MESES_LARGOS[d.month - 1]}", d.strftime("%d.%m.%Y")])


act = [e for e in vigentes if e.baja is None]
elegibles = [e for e in act if (CORTE - e.ingreso).days >= 365]
novatos = [e for e in act if (CORTE - e.ingreso).days < 365]
sol = []
for e in R.sample(elegibles, 110) + R.sample(novatos, 8):
    per = e.persona
    inicio = fecha_aleatoria(date(2026, 12, 1), date(2027, 1, 15))
    while not laborable(inicio):
        inicio += timedelta(days=1)
    dias_sol = R.randint(2, 10)
    fin = dia_n_laborable(inicio, dias_sol)
    primer = per["nombre"].split()[0]
    forma = R.choices(["completo", "apellidos_primero", "corto", "mayus"], [40, 25, 20, 15])[0]
    nombre = {"completo": f"{per['nombre']} {per['ap_p']} {per['ap_m']}",
              "apellidos_primero": f"{per['ap_p']} {per['ap_m']} {per['nombre']}",
              "corto": f"{primer} {per['ap_p']}",
              "mayus": sin_acentos(f"{per['nombre']} {per['ap_p']}").upper()}[forma]
    if R.random() < 0.08:
        k = R.randint(1, len(nombre) - 2)
        nombre = nombre[:k] + nombre[k + 1:]                      # letra comida al capturar
    num = ""
    if R.random() < 0.55:
        num = str(e.num)
        if R.random() < 0.08:
            num = num[0] + num[2] + num[1] + num[3:]              # dígitos volteados
    jefe = ocupante(e.plaza.jefe, CORTE)
    autoriza = "" if (jefe is None or R.random() < 0.10) else \
        f"{R.choice(['Ing. ', 'Lic. ', ''])}{jefe.persona['ap_p']}"
    sol.append({
        "Nombre del trabajador": nombre,
        "No. empleado": num,
        "Fecha de solicitud": fecha_texto(fecha_aleatoria(date(2026, 11, 3), date(2026, 11, 30))),
        "Del": fecha_texto(inicio),
        "Al": fecha_texto(fin),
        "Días": dias_sol if R.random() < 0.88 else dias_sol + R.choice([-2, -1, 1, 2]),
        "Autorizó": autoriza,
        "Observaciones": R.choices(["", "sin firma del jefe", "fecha poco legible", "lo cubre un compañero de línea",
                                    "urgente"], [70, 10, 6, 10, 4])[0],
    })
sol = pd.DataFrame(sol)
sol = pd.concat([sol, sol.sample(4, random_state=SEMILLA)]).sample(frac=1, random_state=SEMILLA)

# ---------------------------------------------------------------- Guardar
CRUDO.mkdir(parents=True, exist_ok=True)
df.to_excel(CRUDO / "empleados_sistema_legado.xlsx", index=False, sheet_name="Reporte")
inc.to_csv(CRUDO / "checador_incidencias_2025_2026.csv", index=False, encoding="cp1252")
he.to_csv(CRUDO / "horas_extra_semanales.csv", index=False)
tab.to_excel(CRUDO / "tabulador_salarial_2026.xlsx", index=False, sheet_name="Tabulador")
sol.to_excel(CRUDO / "solicitudes_vacaciones_papel.xlsx", index=False, sheet_name="Captura")

print(f"Empleados en el extracto: {len(df)}  (activos reales: {len(act)})")
print(f"Incidencias: {len(inc)}  ·  Horas extra: {len(he)} semanas  ·  Solicitudes en papel: {len(sol)}")
print(f"Archivos en {CRUDO}")
