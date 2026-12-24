# Evidencias y metodología

La serie final se ejecutó en una copia aislada tras ajustar la regla de Zabbix. Incluye tres caídas de HTTP y una del enlace. Los [tres tickets de práctica en inglés](../tickets/) documentan los ensayos anteriores a esta serie.

## Cuatro cortes y ocho eventos

| Caso | Alerta | Detección | Cierre desde la orden de restitución |
|---|---|---:|---:|
| HTTP aislado | HTTP | 85,930 s | 59,376 s |
| Primer corte del par | HTTP | 77,586 s | 58,530 s |
| Segundo corte del par | HTTP | 87,914 s | 58,016 s |
| Caída del enlace | ICMP | 79,248 s | 25,201 s |

El caso más exigente fue el par de cortes. Hubo un solo sondeo HTTP exitoso entre ambos. El primer problema se cerró cuando el segundo corte ya había empezado, pero antes de la segunda alerta. Para distinguir las dos incidencias se conservó el vínculo de cada apertura con su propia recuperación. Durante el corte de enlace también falló la web y solo se abrió el problema de conectividad.

En [incidentes.csv](incidentes.csv) cada fila representa un evento. Los códigos A1 a A4 y C1 a C4 son alias. El campo `cierre_ref` conserva la asociación registrada por Zabbix. Cada apertura incluye los instantes en que se ordenó cortar y restituir el servicio o enlace. La restitución se comprobó después de ejecutar la orden. Los tiempos están en segundos desde el primer corte y se redondearon a seis decimales.

- **Detección** = instante del evento PROBLEMA menos `corte_s`.
- **Cierre desde la orden de restitución** = instante del evento OK vinculado menos `restitucion_s`.

El segundo intervalo incluye el tiempo necesario para restituir el servicio y evaluar nuevas muestras. La prueba midió el registro de eventos en Zabbix. No midió el envío de notificaciones ni garantiza estos tiempos en otras redes.

## Las 15 muestras del par de cortes

[muestras-par.csv](muestras-par.csv) conserva las observaciones desde la orden del primer corte del par hasta la orden de reponer el segundo. El tiempo en segundos se mide desde el primer corte del ensayo completo, igual que en el archivo de incidentes. La cronología del par usa como origen el segundo 218,186323 del ensayo. La diferencia entre el primer cierre y el segundo corte es 355,899021 s menos 328,224719 s, equivalente a 27,674302 s. Los resultados se redondean al final.

Los siete pings fueron correctos. El indicador de paso web fallido siguió la secuencia 1, 1, 1, 0, 1, 1, 1. El único cero significa que el escenario terminó bien. El código HTTP 200 de ese ciclo se registró por separado. No se rellenaron los otros ciclos con un código anterior.

El verificador exige que tanto el 200 como el paso correcto hayan ocurrido entre las órdenes de reposición y de nuevo corte. También comprueba que las dos aperturas y el primer cierre coincidan con las marcas de las muestras web observadas. El primer cierre coincide con la llegada de un fallo nuevo, pero la regla con desplazamiento evalúa el éxito anterior. Esta condición reproduce el caso medido. No es una política universal para alertas.

## Tres arranques de prueba y uno de entrega

En la máquina principal se verificaron tres arranques en frío con apagado ordenado. Después de crear la snapshot en frío hubo un cuarto arranque y la máquina quedó en servicio. El primer ciclo incluyó 42 lecturas del reloj virtual en 20 min y 15,7 s sin pausas ni pérdida de tiempo registrada.

| Campo de [arranques.csv](arranques.csv) | Qué mide |
|---|---|
| `systemd_s` | Tiempo de inicio de Ubuntu según systemd. Los tres ciclos de prueba tardaron entre 9,348 y 9,674 s. |
| `control_servicios_s` | Desde el inicio del lanzamiento en el anfitrión hasta completar los controles autenticados, incluida la espera de NTP. Los tres ciclos tardaron entre 54,491 y 55,285 s. |
| `ntp`, `http_panel`, `postgresql`, `validador_rc` | Sincronización, código del panel de Zabbix, estado de la base y retorno del validador local. Un retorno 0 indica éxito. |
| `avisos_reloj`, `bloqueos_rcu`, `unidades_fallidas` | Avisos de temporización, bloqueos o avisos RCU del kernel y unidades de systemd fallidas. Se separaron los mensajes del controlador gráfico de la VM. |
| `finalrd_previo_s` | Duración del servicio finalrd en el apagado anterior, leída en el arranque siguiente. La última fila permite comprobar el tercer apagado. |
| `estado_al_cierre` | S5 indica que la VM alcanzó el estado apagado. En la última fila se registra la entrega en servicio. |

La observación cubre esos ciclos con el anfitrión despierto y conectado a corriente. No permite estimar disponibilidad continua.

## Comprobación local

Se requiere Python 3.10 o posterior, sin dependencias externas. Ejecutá ambos comandos desde la raíz del repositorio. En Linux y macOS, usá `python3` en lugar de `python`.

```sh
python -B pruebas/verificar.py
python -B -m unittest discover -s pruebas -v
```

El [verificador](../pruebas/verificar.py) comprueba la coherencia de los tres extractos y recalcula los tiempos de los incidentes. En cada caso exige una apertura, el cierre vinculado, la señal esperada y una secuencia temporal válida. También comprueba los resultados de los cuatro arranques. Las [pruebas negativas](../pruebas/test_verificar.py) alteran copias en memoria para comprobar que se rechacen duplicados, recuperaciones ausentes y otros errores.

Los datos se extrajeron de los eventos de Zabbix, las marcas del ensayo, los controles de Ubuntu y los registros del hipervisor. Se omitieron identificadores originales, fechas absolutas y registros privados. La comprobación es local y se limita a los CSV. No consulta la máquina en vivo ni puede demostrar la autenticidad o integridad del historial original.
