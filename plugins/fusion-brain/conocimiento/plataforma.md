# Plataforma: límites, ajustes, errores, velocidad, cadenas y horarios

> (Adobe) es documentación oficial leída en su Markdown fuente; (medido) es comportamiento observado en una instancia real con una prueba que podía fallar. Al 15 de diciembre de 2026.

## Límites (Adobe, "Fusion performance guardrails")

| Límite | Valor |
| --- | --- |
| Duración de una ejecución | 40 minutos; se corta después del siguiente ciclo u operación |
| Una operación | normalmente 40 segundos |
| Memoria por ejecución | 1 GB |
| Archivos | 1 GB de capacidad total; bajar y subir 400 MB cuesta 800 MB. Módulos sin soporte de archivos grandes: 200 MB |
| Blueprint | 5 MB máximo, menos de 3 MB recomendado |
| Módulos | sin tope; más de 150 rinde mal |
| Payload de webhook | 5 MB |
| Webhook | 100 peticiones por segundo; después, 429 |
| Cola de webhook | 100.000 eventos; llena, rechaza con 400 "Queue is full", y en Workfront y Planning la suscripción se desactiva y se congela |
| Payloads guardados | 30 días |
| Respuesta de webhook | 5 minutos |
| Webhook sin escenario | se desactiva a los 5 días; también si solo está en escenarios inactivos hace más de 30 días; desactivado y sin escenario 30 días, se borra |
| Historial | 100 MB por ejecución; una entrada o salida de más de 15 MB no aparece |
| Ejecuciones incompletas | 1 GB o 100 por escenario |
| Break con reintento | 10 fallas seguidas en 2 minutos desactivan el escenario |
| Ejecuciones concurrentes visibles | 5 en la página del escenario |
| Navegador | solo basados en Chrome |

## Ajustes del escenario (Adobe, con lo medido)

Los valores por defecto que Adobe no escribe salen de blueprints exportados (medido).

| Ajuste | Por defecto | Qué hacer |
| --- | --- | --- |
| Sequential processing | apagado | Encender solo si el orden importa. Con ejecuciones incompletas, detiene la secuencia hasta resolverlas. (medido) Con disparador instantáneo, los eventos se quedaron en cola mientras estuvo encendido |
| Data is confidential | apagado | Encendido no guarda bundles: imposible depurar. Apagado mientras pruebas |
| Allow storing of incomplete executions | apagado | Encendido, un error deja la ejecución en una cola para resolverla; apagado, rollback |
| Enable data loss | apagado | Solo si seguir corriendo importa más que el dato que falló |
| Auto commit | encendido | Apagarlo cuando todo debe salir o nada (solo módulos marcados ACID) |
| Commit trigger last | encendido | El disparador confirma solo si la corrida sale bien, y lo que falló se toma de nuevo. Apagarlo solo si reprocesar causa efectos duplicados. Ver Cadenas |
| Maximum number of cycles | 1 | Solo para disparadores por sondeo; con disparador instantáneo se ignora |
| Number of consecutive errors | 3 | No cuenta DataError, DuplicateDataError, ModuleTimeoutError ni ConnectionError. **Con disparador instantáneo se ignora: el escenario se desactiva al primer error** |
| Temporary debug logs | apagado | Las corridas programadas no guardan petición y respuesta; "Run once" sí. Se encienden por 1 hora, 1 día, la siguiente corrida o 10 corridas. Solo en el editor nuevo y si la organización tiene la función |
| Worker pool | | Visible si la organización tiene más de uno |

## Errores (Adobe)

**Tipos y comportamiento por defecto:**

- `ConnectionError` y `RateLimitError`: en el primer módulo, se reintenta toda la corrida a intervalos crecientes (10 min, 1 h, 3 h, 12 h, 24 h) y después se desactiva. En otro módulo, depende de "Allow storing of incomplete executions".
- `DataError` y `DuplicateDataError`: con incompletas, la corrida va a la cola de incompletas y el escenario sigue con su horario.
- `InvalidAccessTokenError`: para de inmediato.
- `IncompleteDataError`: solo en disparadores, por ejemplo un documento que todavía se está subiendo.
- `RuntimeError`: cuenta para "Number of consecutive errors".
- `InconsistencyError`: error en la fase de commit o rollback.

**Directivas** (solo dentro de una ruta de error). En el blueprint la ruta es la lista `onerror` del módulo y termina en la directiva. Los cinco nombres son `builtin:Resume`, `builtin:Ignore`, `builtin:Break`, `builtin:Commit` y `builtin:Rollback` (medido: los acepta el validador de Fusion, 15 de diciembre de 2026):

| Directiva | Qué hace | Estado |
| --- | --- | --- |
| Resume | Da una salida sustituta y sigue | success |
| Ignore | Ignora el error y no procesa lo que sigue en esa ruta | success |
| Break | Guarda la corrida en incompletas para resolverla o reintentarla | warning |
| Commit | Para y confirma lo hecho | success |
| Rollback | Para y revierte; es lo que pasa por defecto sin manejador ni incompletas | error |

- Jerarquía: módulo, router, router padre, manejo por defecto. Un router al inicio con manejador funciona como manejador global.
- Una ruta de error con módulos y sin directiva aplica Ignore.
- Una ruta de error puede tener filtros (por ejemplo, solo `DataError`) y un router para distintos tipos.
- **No hay directiva Retry:** se imita con Break (intervalo mínimo 1 minuto) o con un Repeater más Sleep más Ignore.
- **No hay módulo Throw:** se imita forzando un error, por ejemplo con "Parse JSON" sobre un texto inválido, y poniendo la directiva en su ruta de error.

## Velocidad (Adobe, "Speed up scenarios")

- Los escenarios de un pool comparten workers y una cola; cada worker libre toma el siguiente mensaje.
- Sequential processing reserva un worker: un mensaje a la vez, en orden.
- **Sequential batching**: sequential más Maximum number of cycles; un worker, una llamada a la vez, pero lotes por corrida. Sirve cuando el sistema destino no aguanta paralelo.
- **Fan-out**: cada ítem a un hijo con Fire and Forget o por HTTP a un webhook; los workers libres corren los hijos en paralelo. Esperar a cada hijo lo vuelve secuencial.
- **Prioridad de webhook**: en la página Webhooks, columna Priority; la cambian administradores de equipo u organización.
- **Cola justa en un data store** cuando el destino acepta una escritura a la vez: un escenario de entrada escribe registros, y un despachador secuencial toma el de menor `rank = max(round, último rank del proyecto) + 1`.
- **HTTP a un hijo**: si el hijo termina con Webhook response, el padre espera hasta 5 minutos; si no, recibe "Accepted" y sigue.

## Cadenas (Adobe; disponibles para todos desde la semana del 7 de diciembre de 2026)

- Padre: `Call a child scenario`. Hijo: `Receive data from parent` (disparador, con una data structure) y `Return response to parent`.
- El hijo **tiene que devolver respuesta**: los hijos que no devuelven datos no están soportados. `Return response to parent` debe alcanzarse en **todas las rutas y también en error**; si no, el padre espera para siempre.
- La espera no cuenta contra los 40 minutos del padre, pero no hay límite global: un hijo colgado deja al padre esperando sin error. Usar cadenas para pasar de 40 minutos es una señal de riesgo, no una solución.
- Dos niveles como máximo. Sin recursión: el hijo no debe disparar al padre, ni dos hijos llamarse entre sí; Adobe desactiva los escenarios recursivos.
- Fire and Forget: el padre no sabe si el hijo corrió. Solo para registros o avisos con monitoreo aparte.
- El historial es por escenario; no hay una traza unificada.
- **Commit trigger last en un padre que espera, sin resolver:** hasta el 11 de diciembre de 2026 la página "Chain modules" decía que no se encendiera "Commit trigger last" con Fire and Forget apagado, porque reintentaba el escenario mientras esperaba al hijo y creaba un bucle de reintentos sin límite, y la página de cadenas recomendaba no usarlo con cadenas. Adobe borró las dos advertencias ese día sin decir que el comportamiento cambió, y el ajuste viene encendido por defecto. Antes de poner en producción un padre que espera, prueba ese caso en un escenario descartable, o apaga "Commit trigger last" en el padre y maneja los reintentos con una ruta de error con tope.

## Horarios (medido)

- Un escenario creado por la API queda con `scheduling` `indefinitely` cada 900 segundos. Antes de activarlo, pon el horario correcto (`{"type": "on-demand"}` si publica o escribe algo; `{"type": "daily", "time": "07:00"}`; `{"type": "weekly", "days": [5], "time": "12:00"}`; `{"type": "monthly", "days": [1], "time": "06:00"}`).
- La hora se interpreta en la **zona de la organización**, no en la del perfil de quien lo crea; la interfaz muestra las corridas en la zona del perfil. En `days`, 4 fue jueves y 5 viernes. Confírmalo con una corrida real.
- El horario real está en `scheduling` de `fusion_scenarios_get`, no en la descripción.
- Fusion guarda unos 30 días de historial de ejecuciones.
