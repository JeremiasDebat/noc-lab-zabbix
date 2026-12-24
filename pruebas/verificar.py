"""Comprueba los tres extractos publicados sin consultar la red ni el servidor."""

import csv
import re
from decimal import Decimal
from pathlib import Path


DATOS = Path(__file__).resolve().parents[1] / "evidencias"
CASOS = {"aislado": "HTTP", "par-1": "HTTP", "par-2": "HTTP", "enlace": "ICMP"}
CICLOS = ["prueba-1", "prueba-2", "prueba-3", "posterior"]
COLUMNAS = {
    "incidentes.csv": (
        "caso senal estado evento cierre_ref corte_s restitucion_s evento_s cierre"
    ).split(),
    "muestras-par.csv": "muestra_s indicador valor".split(),
    "arranques.csv": (
        "ciclo systemd_s control_servicios_s ntp http_panel postgresql validador_rc "
        "avisos_reloj bloqueos_rcu unidades_fallidas finalrd_previo_s estado_al_cierre"
    ).split(),
}


def exigir(condicion, mensaje):
    if not condicion:
        raise ValueError(mensaje)


def extraer(archivo, columnas):
    lector = csv.DictReader(archivo, strict=True)
    exigir(lector.fieldnames == columnas, "Encabezado incorrecto")
    filas = []
    for fila in lector:
        exigir(None not in fila and None not in fila.values(),
               f"Cantidad de campos incorrecta en la línea {lector.line_num}")
        filas.append(fila)
    exigir(filas, "Faltan datos")
    return filas


def leer(nombre):
    exigir(nombre in COLUMNAS, "Extracto desconocido")
    try:
        with (DATOS / nombre).open(encoding="utf-8-sig", newline="") as archivo:
            return extraer(archivo, COLUMNAS[nombre])
    except (OSError, UnicodeError, csv.Error):
        raise ValueError(f"No se pudo leer {nombre} como CSV en UTF-8") from None


def segundos(valor):
    """Las marcas del ensayo son segundos no negativos con hasta seis decimales."""
    exigir(re.fullmatch(r"[0-9]+(?:\.[0-9]{1,6})?", valor), "Tiempo inválido")
    return Decimal(valor)


def incidentes(filas):
    exigir({f["caso"] for f in filas} == CASOS.keys(), "Faltan casos o hay casos ajenos")
    ids = {f["evento"].strip() for f in filas}
    exigir("" not in ids and len(ids) == len(filas), "Evento vacío o repetido")
    tiempos = {}
    cierre_previo = None
    for numero, (caso, senal) in enumerate(CASOS.items(), 1):
        grupo = [f for f in filas if f["caso"] == caso]
        exigir(all(f["senal"] == senal for f in grupo), f"Señal incorrecta en {caso}")
        exigir(sorted(f["estado"] for f in grupo) == ["OK", "PROBLEMA"],
               f"Se esperaba una apertura y un cierre en {caso}")
        apertura = next(f for f in grupo if f["estado"] == "PROBLEMA")
        cierre = next(f for f in grupo if f["estado"] == "OK")
        exigir(apertura["evento"] == f"A{numero}" and cierre["evento"] == f"C{numero}",
               f"Alias incorrectos en {caso}")
        exigir(apertura["cierre_ref"] == cierre["evento"], f"Cierre mal asociado en {caso}")
        exigir(cierre["cierre"] == "automatico", f"Cierre sin confirmar en {caso}")
        exigir(not any([apertura["cierre"], cierre["cierre_ref"], cierre["corte_s"],
                        cierre["restitucion_s"]]), f"Campos contradictorios en {caso}")
        corte = segundos(apertura["corte_s"])
        repuesto = segundos(apertura["restitucion_s"])
        problema = segundos(apertura["evento_s"])
        resuelto = segundos(cierre["evento_s"])
        exigir(corte < problema < repuesto < resuelto, f"Cronología incorrecta en {caso}")
        if cierre_previo is None:
            exigir(corte == 0, "El primer corte define el origen temporal")
        elif caso == "par-2":
            exigir(corte < cierre_previo < problema, "Se perdió el solapamiento del par")
        else:
            exigir(cierre_previo < corte, f"Corte fuera de secuencia en {caso}")
        cierre_previo = resuelto
        tiempos[caso] = (problema - corte, resuelto - repuesto)
    return tiempos


def comprobar_par(eventos, muestras):
    """Cruza los eventos ya validados con las muestras del par de cortes."""
    par = {(e["caso"], e["estado"]): e for e in eventos if e["caso"] in ("par-1", "par-2")}
    a, b = (par[nombre, "PROBLEMA"] for nombre in ("par-1", "par-2"))
    inicio = segundos(a["corte_s"])
    repuesto = segundos(a["restitucion_s"])
    segundo = segundos(b["corte_s"])
    fin = segundos(b["restitucion_s"])
    cierre = segundos(par["par-1", "OK"]["evento_s"])
    exigir(inicio < repuesto < segundo < cierre < segundos(b["evento_s"]) < fin,
           "Se perdió la superposición observada entre el segundo corte y la primera alerta")
    series = {"icmp": [], "codigo_http": [], "paso_fallido": []}
    anterior = inicio
    for fila in muestras:
        t = segundos(fila["muestra_s"])
        exigir(anterior < t < fin, "Muestras fuera de orden o del intervalo")
        anterior = t
        exigir(fila["indicador"] in series, "Indicador desconocido")
        series[fila["indicador"]].append((t, fila["valor"]))
    exigir([v for _, v in series["icmp"]] == ["1"] * 7, "Secuencia ICMP distinta")
    web = series["paso_fallido"]
    exigir([v for _, v in web] == ["1", "1", "1", "0", "1", "1", "1"],
           "Se esperaba una única muestra web sana entre dos grupos de fallos")
    exigir(len(series["codigo_http"]) == 1, "Se esperaba un único código HTTP")
    instante, codigo = series["codigo_http"][0]
    exigir(codigo == "200" and repuesto < instante < segundo and repuesto < web[3][0] < segundo,
           "No se acreditó HTTP 200 y paso correcto en la ventana intermedia")
    # En este extracto los tres eventos coinciden con muestras web concretas.
    # El instante de evaluación es distinto del instante del último éxito.
    exigir(web[2][0] == segundos(a["evento_s"]) and web[6][0] == segundos(b["evento_s"]),
           "Las aperturas del par no coinciden con los terceros fallos observados")
    exigir(web[4][0] == cierre, "El primer cierre no coincide con la muestra registrada")
    return cierre - segundo


def arranques(filas):
    exigir([f["ciclo"] for f in filas] == CICLOS, "Secuencia de arranques incorrecta")
    for fila in filas:
        ciclo = fila["ciclo"]
        exigir(0 < segundos(fila["systemd_s"]) < segundos(fila["control_servicios_s"]),
               f"Tiempos de inicio incoherentes en {ciclo}")
        exigir(segundos(fila["finalrd_previo_s"]) > 0, f"Revisar apagado previo en {ciclo}")
        esperados = {
            "ntp": "si", "http_panel": "200", "postgresql": "ok", "validador_rc": "0",
            "avisos_reloj": "0", "bloqueos_rcu": "0", "unidades_fallidas": "0",
            "estado_al_cierre": "en_servicio" if ciclo == "posterior" else "S5",
        }
        for campo, esperado in esperados.items():
            exigir(fila[campo] == esperado, f"Revisar {campo} en {ciclo}")


if __name__ == "__main__":
    try:
        eventos = leer("incidentes.csv")
        medidas = incidentes(eventos)
        desfase = comprobar_par(eventos, leer("muestras-par.csv"))
        arranques(leer("arranques.csv"))
    except ValueError as error:
        raise SystemExit(f"Extracto rechazado. {error}") from None
    for nombre, (deteccion, recuperacion) in medidas.items():
        print(f"{nombre:8}  detección {deteccion:.3f} s  cierre tras restitución {recuperacion:.3f} s")
    print(f"El primer cierre del par llegó {desfase:.3f} s después del segundo corte.")
    print("Extracto coherente. Cuatro aperturas, cuatro cierres automáticos y cuatro arranques.")
