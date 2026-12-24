# Arquitectura del laboratorio

Instalé Ubuntu Server 24.04 LTS en VirtualBox y configuré el acceso desde Windows. Con el servidor y su base operativos, añadí una sucursal en otro espacio de red de la misma VM. El panel, el agente y la sede cumplen funciones diferentes.

[Ver el diagrama de la red](topologia.png)

## Flujo de las comprobaciones

1. Zabbix Server ejecuta una prueba ICMP y un escenario HTTP cada 30 segundos. La sede no necesita un agente para estas dos pruebas.
2. Los paquetes cruzan un par de interfaces Ethernet virtuales, o *veth*. Cada extremo pertenece a un espacio de red distinto. La sede tiene sus propios sockets, interfaces y rutas.
3. En la sede, un servidor de Python entrega una página conocida. El escenario web exige tanto HTTP 200 como el texto esperado. El límite del paso es de 5 segundos.
4. Zabbix guarda los resultados y eventos en PostgreSQL 16. El operador consulta el panel servido por Nginx y PHP-FPM. Agent 2 recoge las métricas del propio sistema Linux.

El segmento de tránsito usa un prefijo /30. Tiene dos direcciones de host utilizables, una por extremo. El tráfico se resuelve mediante una ruta conectada directamente, sin pasar por el reenvío que utiliza el navegador del operador. Las pruebas de la sede tampoco dependen de la resolución de nombres.

## Persistencia de la red

La unidad web de systemd está habilitada para el arranque. Con `Requires` solicita la unidad de red y con `After` espera su inicio. La unidad de red ejecuta una tarea de tipo `oneshot` que prepara el espacio de red, el enlace y el direccionamiento. Con `RemainAfterExit=yes` es normal verla en `active (exited)` una vez terminado el trabajo.

La unidad web conserva un proceso y se espera `active (running)`. Al arrancar, `ExecStartPost` verifica la página dentro del espacio de la sede. Una segunda prueba desde el NOC comprueba también el enlace virtual. La política `Restart=no` significa que el inicio durante el arranque y la reposición durante una incidencia son operaciones distintas.

## Diagnóstico por síntomas

| Observación | Comprobación | Cómo interpretar el resultado |
|---|---|---|
| El panel responde, pero los datos parecen antiguos | Comparar la hora del servidor y los últimos valores con el intervalo de sondeo | El panel puede mostrar datos anteriores a la interrupción |
| No se recibe respuesta a ping | Revisar ambos extremos, rutas de ida y vuelta y filtrado de ICMP | Un ping aislado no determina la causa |
| Hay ping y el sitio rechaza la conexión | Revisar el socket de escucha en el espacio de la sede, el proceso y el registro de la unidad | Un servidor que escucha en otro espacio de red no atiende al destino previsto |
| Hay HTTP 200 y falla el escenario | Comprobar edad de la muestra y contenido de la respuesta | El último código puede estar desactualizado o corresponder a una página incorrecta |

En las comprobaciones bidireccionales llegaron cuatro paquetes de cuatro en cada sentido. La página coincidió byte a byte con el archivo servido. Ambos extremos comparten kernel, CPU y almacenamiento, por lo que la caída de la VM detiene también al observador. La medición no caracteriza una WAN real.

## Operación, aislamiento y recuperación

Administré el laboratorio con PowerShell 7 y SSH. Los reenvíos de VirtualBox para el panel y la consola se limitaron al propio equipo. El acceso al panel y el escenario web de la sucursal recorren caminos distintos.

| Entorno | Para qué se usó |
|---|---|
| VM principal | Alojamiento del servidor y la sede. Validación final de servicios, ciclos de arranque y recepción de datos. |
| Clon de pruebas | Instalación y prueba de la persistencia. Detecté que un control de lectura del espacio de red daba un falso negativo por permisos. Corregí la comprobación y repetí la validación después de reiniciar. |
| VM de recuperación | Importación de la OVA en disco propio, red de solo anfitrión y ensayo final de fallas y ajustes antes de aplicarlos a la principal. |

### Criterio de operación

Si la VM ya está encendida, el iniciador valida esa instancia. Revisa la identidad del panel y la API, el reloj de Ubuntu, los avisos del kernel, los servicios, la lectura de la base y la respuesta de la sede. Después consulto por separado los datos recientes y los problemas abiertos.

Descarté los arranques asistidos o con avisos de tiempo. El perfil que funcionó en este equipo combinó una CPU virtual, afinidad del proceso, compensación gradual del reloj, ajuste de temporizadores y selección temporal del modo de energía. Conservé activa la vigilancia del kernel. Los resultados están acotados al equipo de prueba despierto y conectado a corriente.

### Qué se recuperó

- Importé la exportación en frío después de comprobar su huella SHA-256. Validé la aplicación con los datos de esa VM.
- Restauré el volcado lógico en un clúster PostgreSQL vacío y separado. Comprobé configuración e histórico. El panel no se conectó a ese clúster de prueba.
- Creé la snapshot final con la principal apagada y verifiqué el árbol de ocho puntos. Probé el arranque posterior sin restaurar esa snapshot.

La OVA y el volcado son anteriores al ajuste final de las alertas y comparten el disco físico. Para cubrir una pérdida del equipo haría falta una copia en otro medio. Los discos, los respaldos y los scripts de administración de Windows permanecen privados. La [configuración de la sucursal](../config/) incluye ambas unidades de systemd, el lanzador y el módulo de red de Linux.

[Cómo se evalúan las alertas](alertas.md) · [Evidencias y límites](../evidencias/README.md) · [Volver al caso](../README.md)
