"""Las alteraciones de los casos negativos solo existen en memoria."""

import unittest
from decimal import Decimal
from io import StringIO

from verificar import COLUMNAS, arranques, comprobar_par, extraer, incidentes, leer, segundos


class Extractos(unittest.TestCase):
    def setUp(self):
        self.eventos = leer("incidentes.csv")
        self.ciclos = leer("arranques.csv")

    def test_serie_publicada(self):
        medidas = incidentes(self.eventos)
        self.assertEqual(len(medidas), 4)
        self.assertEqual(round(medidas["par-1"][0], 3), Decimal("77.586"))
        self.assertEqual(round(medidas["enlace"][1], 3), Decimal("25.201"))
        arranques(self.ciclos)

    def test_apertura_extra_con_otro_alias(self):
        self.eventos.append(dict(self.eventos[0], evento="otro"))
        with self.assertRaises(ValueError):
            incidentes(self.eventos)

    def test_comprueba_cada_recuperacion(self):
        for cierre in (f for f in self.eventos if f["estado"] == "OK"):
            sin_cierre = [f for f in self.eventos if f != cierre]
            with self.subTest(caso=cierre["caso"]), self.assertRaises(ValueError):
                incidentes(sin_cierre)

    def test_detecta_inconsistencias_con_ocho_eventos(self):
        cambios = [
            (0, "cierre_ref", "C2"),       # Vincula otro incidente.
            (1, "cierre", "manual"),        # Cierre no automático.
            (2, "evento", "A1"),            # Reutiliza un identificador.
            (3, "evento_s", "0"),          # Cierre anterior al corte.
            (4, "estado", "OK"),           # Dos cierres, sin apertura.
            (5, "evento_s", "NaN"),        # Tiempo no medible.
            (6, "senal", "HTTP"),          # Atribuye el fallo de red a la web.
        ]
        for indice, campo, valor in cambios:
            alterados = [fila.copy() for fila in self.eventos]
            alterados[indice][campo] = valor
            with self.subTest(campo=campo, valor=valor), self.assertRaises(ValueError):
                incidentes(alterados)

    def test_solo_un_exito_separa_los_cortes(self):
        muestras = leer("muestras-par.csv")
        self.assertEqual(comprobar_par(self.eventos, muestras), Decimal("27.674302"))
        for indicador, valor in [("paso_fallido", "0"), ("codigo_http", "200"), ("icmp", "1")]:
            copia = [f.copy() for f in muestras]
            fila = next(f for f in copia if f["indicador"] == indicador and f["valor"] == valor)
            fila["valor"] = "500" if indicador == "codigo_http" else str(1 - int(valor))
            with self.subTest(indicador=indicador), self.assertRaises(ValueError):
                comprobar_par(self.eventos, copia)

    def test_exito_fuera_del_intervalo(self):
        muestras = leer("muestras-par.csv")
        next(f for f in muestras if f["valor"] == "0")["muestra_s"] = "330"
        with self.assertRaises(ValueError):
            comprobar_par(self.eventos, muestras)

    def test_http_200_con_reloj_incorrecto(self):
        self.ciclos[0]["avisos_reloj"] = "1"
        with self.assertRaises(ValueError):
            arranques(self.ciclos)

    def test_falta_el_arranque_posterior(self):
        with self.assertRaises(ValueError):
            arranques(self.ciclos[:-1])

    def test_encabezados_y_filas_incorrectas(self):
        encabezado = "muestra_s,indicador,valor\n"
        for contenido in (
            "muestra_s,indicador,valor,valor\n2,icmp,1,1",
            "muestra_s,indicador,valor,extra\n2,icmp,1,x",
            "muestra_s,valor,indicador\n2,1,icmp",
            encabezado, encabezado + "2,icmp", encabezado + "2,icmp,1,x",
        ):
            with self.subTest(csv=contenido), self.assertRaises(ValueError):
                extraer(StringIO(contenido), COLUMNAS["muestras-par.csv"])

    def test_tiempos_invalidos_no_se_imprimen(self):
        for valor in ("-1", "NaN", "Infinity", "1e12", "0.0000001", "dato ajeno"):
            with self.subTest(valor=valor), self.assertRaisesRegex(ValueError, "^Tiempo inválido$"):
                segundos(valor)

    def test_solo_se_leen_los_extractos_previstos(self):
        with self.assertRaisesRegex(ValueError, "^Extracto desconocido$"):
            leer("otro.csv")

    def test_el_orden_entre_casos_tambien_importa(self):
        for indice, campo, valor in (
            (0, "corte_s", "1"),       # El origen cambió.
            (1, "evento_s", "250"),    # El aislado invade el par.
            (3, "evento_s", "320"),    # El primer cierre precede al segundo corte.
            (6, "corte_s", "415"),     # El enlace se corta durante el par.
        ):
            copia = [f.copy() for f in self.eventos]
            copia[indice][campo] = valor
            with self.subTest(indice=indice), self.assertRaises(ValueError):
                incidentes(copia)

    def test_cierre_duplicado_con_otro_alias(self):
        self.eventos.append(dict(self.eventos[1], evento="C5"))
        with self.assertRaises(ValueError):
            incidentes(self.eventos)

    def test_muestras_ausentes_duplicadas_o_desconocidas(self):
        muestras = leer("muestras-par.csv")
        for filas in (
            muestras[1:],
            [muestras[0], *muestras],
            [dict(muestras[0], indicador="otro"), *muestras[1:]],
            [f for f in muestras if f["indicador"] != "codigo_http"],
        ):
            with self.assertRaises(ValueError):
                comprobar_par(self.eventos, filas)

    def test_cruce_de_eventos_con_muestras_del_par(self):
        # Se mantiene el orden temporal, pero deja de coincidir la marca de un evento.
        for indice, instante in ((2, "296"), (3, "356"), (4, "417")):
            copia = [f.copy() for f in self.eventos]
            copia[indice]["evento_s"] = instante
            incidentes(copia)
            with self.subTest(indice=indice), self.assertRaises(ValueError):
                comprobar_par(copia, leer("muestras-par.csv"))

    def test_no_basta_con_que_el_panel_responda(self):
        for campo, valor in (
            ("ntp", "no"), ("postgresql", "fallo"), ("validador_rc", "1"),
            ("bloqueos_rcu", "1"), ("unidades_fallidas", "1"), ("finalrd_previo_s", "0"),
            ("estado_al_cierre", "S5"), ("control_servicios_s", "1"),
        ):
            copia = [f.copy() for f in self.ciclos]
            copia[-1][campo] = valor
            with self.subTest(campo=campo), self.assertRaises(ValueError):
                arranques(copia)


if __name__ == "__main__":
    unittest.main()
