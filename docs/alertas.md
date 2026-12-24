# Cómo separar una caída HTTP de una pérdida de enlace

En los ensayos iniciales documenté tres tickets de práctica. Al repetir la prueba web, un único corte produjo dos aperturas. La corrección debía evitar esa reapertura y seguir detectando dos incidentes reales separados por una sola respuesta correcta. La serie de validación en una copia aislada registró **cuatro incidentes, cuatro aperturas y cuatro cierres automáticos**.

## Señales y condiciones

Zabbix comprueba la [sucursal](arquitectura.md) cada 30 segundos. El escenario web tiene un paso, un límite de 5 segundos y dos requisitos de éxito, código 200 y texto esperado. Un 200 antiguo puede seguir visible durante una interrupción. Se revisan también el momento de la muestra y el resultado del escenario.

| Alias | Ítem de Zabbix | Interpretación |
|---|---|---|
| `PING` | `icmpping` | 1 si responde, 0 si falla |
| `FALLO` | `web.test.fail` | 0 si el escenario fue exitoso, valor positivo si falló un paso |

El primer bloque resume las condiciones con los alias de la tabla. Debajo figuran las [expresiones instaladas en Zabbix 7.0](#expresiones-de-zabbix-70). Los símbolos `#2` y `#3` indican cantidades de muestras. El sufijo `:now-10s` toma como referencia el instante de evaluación menos diez segundos.

```text
problema_red  = count(PING, #3, "eq", 0) = 3

problema_http = count(FALLO, #2:now-10s, "gt", 0) = 2
                AND count(PING, #2:now-10s, "eq", 1) = 2

recuperacion_http = last(FALLO, #1:now-10s) = 0
```

### Expresiones de Zabbix 7.0

`BRANCH-01` es el nombre técnico del host que aparece en el panel como `Branch Office 01`.

**Network Down · High**

Problema (`Expression`)

```text
count(/BRANCH-01/icmpping[10.77.20.2,4],#3,"eq",0)=3
```

Recuperación (`OK event generation = Expression`). El campo `recovery_expression` está vacío. Zabbix cierra el problema cuando la expresión anterior deja de cumplirse.

**Web Service Down · Average**

Problema (`Expression`)

```text
count(/BRANCH-01/web.test.fail[HTTP - Branch Web Service],#2:now-10s,"gt",0)=2 and count(/BRANCH-01/icmpping[10.77.20.2,4],#2:now-10s,"eq",1)=2
```

Recuperación (`OK event generation = Recovery expression`). La expresión de problema debe ser falsa y la siguiente expresión debe ser verdadera.

```text
last(/BRANCH-01/web.test.fail[HTTP - Branch Web Service],#1:now-10s)=0
```

### Interpretación de las reglas

- **Red.** Tres resultados ICMP negativos consecutivos abren el problema. Un resultado positivo rompe esa condición y permite el cierre normal.
- **HTTP.** La apertura exige dos fallos web consecutivos y dos pings positivos. Para cerrar, la condición de problema debe dejar de cumplirse y la de recuperación debe cumplirse. Perder el ping por sí solo no acredita una recuperación web.
- **Dependencia.** La condición ICMP forma parte de la expresión HTTP. No se configuró una dependencia explícita entre disparadores.

## Por qué se desplazó la evaluación

ICMP y HTTP pueden llegar en momentos distintos. La hipótesis fue que la evaluación combinaba muestras desfasadas. Se desplazaron diez segundos las tres funciones de la regla HTTP para dar margen a la llegada de datos. El intervalo de sondeo se mantuvo. Exigir dos éxitos web para cerrar habría unido los dos cortes próximos de esta prueba.

El desplazamiento tiene un costo. Las tres aperturas HTTP se registraron entre **77,586 y 87,914 s** desde la orden de corte. Los cierres llegaron entre **58,016 y 59,376 s** desde la orden de reposición. Son tiempos observados en esta serie. El desplazamiento de diez segundos no fija la demora total.

## El caso que distingue dos incidentes

Tomando como origen la orden de reposición del primero de los dos cortes próximos, el histórico mostró esta secuencia.

| Tiempo relativo | Hecho observado |
|---:|---|
| 0 s | Se ordenó reponer el servicio HTTP |
| +28,482 s | Se registró el único éxito web entre las dos caídas, con código 200 |
| +30,856 s | Se ordenó el segundo corte |
| +58,530 s | Zabbix cerró la primera alerta |
| +118,769 s | Zabbix abrió la segunda alerta |

El primer cierre llegó cuando ya había empezado el segundo corte. En ese instante entró otro fallo web. Con el desplazamiento de 10 s, la muestra más reciente que entraba en la evaluación era el éxito anterior. Por eso el estado de la alerta y el del servicio diferían en ese momento. Para distinguirlos se vinculó cada apertura con su evento de recuperación y se contrastó esa pareja con las muestras. Contar solo los problemas visibles en el panel habría ocultado parte de la secuencia.

## Cómo se comprobó la recuperación

Los ensayos incluyeron un corte HTTP aislado, el par de cortes próximos y una pérdida de enlace. Antes de cada corte se programó una reposición de respaldo con un temporizador de `systemd` a 200 segundos. La rutina de salida repuso el recurso, verificó servicio, ping y contenido, y luego canceló el temporizador.

El corte de enlace generó únicamente la alerta de red. La serie completa terminó sin problemas abiertos de la sucursal, cierres manuales ni aperturas adicionales. Tras la serie de validación, apliqué la regla comprobada en la VM principal y verifiqué dos ciclos sanos posteriores sin inducir cortes durante ese control.
