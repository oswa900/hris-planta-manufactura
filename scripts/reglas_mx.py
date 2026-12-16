"""
reglas_mx.py
Validadores de identificadores mexicanos (CURP, RFC, NSS) y reglas de la LFT
que usan los demás scripts. Todo en un solo lugar para poder explicarlo y probarlo.
"""
from __future__ import annotations

import re
import unicodedata

# Salario mínimo general diario (zona general, no frontera). Fuente: CONASAMI / DOF.
# Verifica el valor vigente antes de presentar el proyecto.
SALARIO_MINIMO = {2024: 248.93, 2025: 278.80, 2026: 315.04}

# --- CURP -----------------------------------------------------------------
ESTADOS_CURP = (
    "AS|BC|BS|CC|CL|CM|CS|CH|DF|DG|GT|GR|HG|JC|MC|MN|MS|NT|NL|OC|PL|QT|QR|SP|SL|SR|TC|TS|TL|VZ|YN|ZS|NE"
)
RE_CURP = re.compile(
    r"^[A-Z][AEIOUX][A-Z]{2}\d{2}(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])[HMX]"
    rf"({ESTADOS_CURP})[B-DF-HJ-NP-TV-Z]{{3}}[A-Z\d]\d$"
)
_DICC_CURP = "0123456789ABCDEFGHIJKLMNÑOPQRSTUVWXYZ"


def digito_curp(base17: str) -> str:
    """Dígito verificador de la CURP (posición 18) calculado con el algoritmo de RENAPO."""
    suma = sum(_DICC_CURP.index(c) * (18 - i) for i, c in enumerate(base17))
    return str((10 - suma % 10) % 10)


def curp_valida(curp: str) -> bool:
    return bool(RE_CURP.match(curp)) and digito_curp(curp[:17]) == curp[17]


# --- RFC (persona física) -------------------------------------------------
RE_RFC = re.compile(r"^[A-ZÑ&]{4}\d{6}[A-Z\d]{2}[A\d]$")

# --- NSS (IMSS) -------------------------------------------------------------
def luhn_digito(payload: str) -> str:
    """Dígito verificador Luhn (el que usa el IMSS en la posición 11 del NSS)."""
    total = 0
    for i, ch in enumerate(reversed(payload)):
        n = int(ch)
        if i % 2 == 0:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return str((10 - total % 10) % 10)


def nss_valido(nss: str) -> bool:
    return bool(re.fullmatch(r"\d{11}", nss)) and luhn_digito(nss[:10]) == nss[10]


# --- LFT ---------------------------------------------------------------------
def dias_vacaciones_lft(anios_cumplidos: int) -> int:
    """Art. 76 LFT (reforma "vacaciones dignas", vigente desde 2023)."""
    if anios_cumplidos < 1:
        return 0
    if anios_cumplidos <= 5:
        return 12 + 2 * (anios_cumplidos - 1)
    return 20 + 2 * ((anios_cumplidos - 1) // 5)


# --- Texto -------------------------------------------------------------------
def sin_acentos(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def clave_texto(s: str) -> str:
    """Normaliza un texto para compararlo contra un catálogo: sin acentos, minúsculas, sin puntuación."""
    s = sin_acentos(str(s)).lower()
    s = re.sub(r"[.,;:]", " ", s)
    return re.sub(r"\s+", " ", s).strip()
