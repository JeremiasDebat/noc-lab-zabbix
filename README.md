# Laboratorio NOC con Zabbix

[English](README.en.md) · [Configuración de la sucursal](config/) · [Tickets de práctica en inglés](tickets/) · [Capturas de Zabbix](docs/capturas/)

Entorno de monitoreo para una sucursal simulada en Linux. El proyecto cubre la instalación de la plataforma, la recolección de métricas, la atención de incidentes y la recuperación del servicio.

**[Informe técnico · 16 páginas](docs/informe.pdf)** · [Arquitectura](docs/arquitectura.md) · [Reglas de alerta](docs/alertas.md) · [Resultados y datos](evidencias/README.md)

![Windows administra una VM con Ubuntu Server, Zabbix y PostgreSQL. Un enlace virtual conecta el monitor con la sucursal simulada.](docs/topologia.png)

## Arquitectura

- **Plataforma.** Ubuntu Server 24.04 LTS en VirtualBox. Administración desde Windows con PowerShell y SSH, con reenvíos limitados al equipo local.
- **Monitoreo.** Zabbix 7 y Agent 2 para las métricas del servidor, PostgreSQL 16 para el histórico y Nginx con PHP-FPM para la interfaz web.
- **Sucursal.** Un *network namespace* con rutas e interfaces propias, conectado al monitor por un par *veth*. Dos unidades de systemd preparan la red y el servicio HTTP al arrancar.

La configuración de la sucursal incluye las unidades instaladas, el lanzador y el [módulo de red](config/network.py) que crea y elimina el enlace virtual. En la unidad HTTP, `lab-user` sustituye al usuario local tanto en `User` como en la ruta de su directorio personal. El validador que invoca `ExecStartPost` se mantiene privado.

## Resultados de validación

| Área | Resultado observado |
|---|---|
| Recolección | 31 de 32 series registraron al menos dos muestras nuevas en unos 135 s. La restante, cantidad de CPU, descarta repeticiones y tiene un latido diario. |
| Operación | El control de inicio detectó un problema de reloj aunque el panel respondía HTTP 200. Después de los ajustes, la VM completó tres arranques en frío sin asistencia. |
| Incidentes | Tres cortes web y una pérdida de enlace en una copia aislada produjeron cuatro aperturas y cuatro cierres automáticos. |
| Recuperación | Importación de una OVA en otra VM y restauración independiente del volcado de PostgreSQL en un clúster vacío. Ambos respaldos preceden al ajuste final de alertas. |

## La sucursal en Zabbix

**Estado de la sucursal.** En una consulta posterior al ensayo, Branch Office 01 respondió al ping sin pérdida de paquetes. El escenario web completó su único paso y devolvió HTTP 200.

![Tablero de Branch Office 01 con disponibilidad ICMP 1, pérdida del 0 %, paso fallido 0 y código HTTP 200.](docs/capturas/tablero-sano.jpg)

**Historial del ensayo final.** El filtro por sucursal muestra los cuatro incidentes resueltos. Cada fila conserva la hora de apertura y la de recuperación.

![Cuatro filas con estado RESOLVED en Zabbix. Tres corresponden a Web Service Down y una a Network Down.](docs/capturas/incidentes-cerrados.jpg)

## Caso de diagnóstico · Dos caídas HTTP cercanas

Los tres tickets de práctica documentan los ensayos previos al ajuste final. Un corte web había generado dos aperturas. Para reducir las reaperturas sin ocultar incidentes distintos, desplacé la evaluación de la regla HTTP diez segundos hacia atrás y mantuve el sondeo cada treinta segundos.

![Dos interrupciones web con un único sondeo correcto entre ambas. Los siete pings respondieron y cada apertura tiene su propio cierre.](docs/cronologia.png)

El primer cierre llegó **27,674 s después de empezar el segundo corte**. El cálculo usa las marcas originales antes de redondear. Un sondeo web correcto entre ambas caídas y el vínculo de cada apertura con su cierre permitieron distinguir dos incidentes reales del duplicado anterior.

[Eventos y recuperaciones](evidencias/incidentes.csv) · [Muestras del par de cortes](evidencias/muestras-par.csv) · [Arranques](evidencias/arranques.csv)

## Verificación local

El [verificador](pruebas/verificar.py) recalcula los tiempos y comprueba la consistencia de los tres CSV. Las [16 pruebas](pruebas/test_verificar.py) incluyen alertas duplicadas, cierres ausentes y fallos de reloj. Requiere Python 3.10 o posterior y utiliza solo la biblioteca estándar.

Ejecutá ambos comandos desde la raíz del repositorio. En Linux y macOS, usá `python3` en lugar de `python`.

```sh
python -B pruebas/verificar.py
python -B -m unittest discover -s pruebas -v
```

## Alcance y autoría

El monitor y la sucursal comparten una VM. Las mediciones corresponden a ensayos controlados con el anfitrión despierto. Los extractos anonimizados permiten repetir el análisis de incidentes y arranques sin conexión. El informe documenta las demás validaciones del proyecto.

Proyecto personal. Monté la infraestructura base a mano y usé IA como apoyo en el diagnóstico de temporización, el desarrollo y la ejecución de scripts, la verificación de resultados y la documentación.

**Jeremías Debat** · [github.com/JeremiasDebat/noc-lab-zabbix](https://github.com/JeremiasDebat/noc-lab-zabbix) · [linkedin.com/in/jeremiasdebat](https://linkedin.com/in/jeremiasdebat)
