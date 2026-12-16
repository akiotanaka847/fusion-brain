# Prueba del agente: blueprint con problemas plantados

`blueprint-trampa.json` es un escenario de seis módulos con doce problemas puestos a propósito. Sirve para comprobar que el agente `fusion-experto` encuentra lo que tiene que encontrar, cada vez que se cambia su archivo.

## Cómo correrla

Con el plugin instalado, abre Claude Code en una carpeta cualquiera y pide:

> Usa el agente fusion-experto. Analiza el blueprint de `execution/eval-agente/blueprint-trampa.json` según tu formato de informe. Supón 200 tareas por evento y 30 eventos al día.

Para probar el archivo del repo sin instalar nada, desde la raíz del repo:

```bash
claude --plugin-dir ./plugins/fusion-brain --agent fusion-brain:fusion-experto
```

## Lo que tiene que encontrar

| # | Problema plantado | Dónde |
| --- | --- | --- |
| 1 | `user/search` dentro del iterador: da lo mismo para cada tarea y se repite 200 veces | Módulo 3 |
| 2 | Sleep de 5 segundos por tarea | Módulo 5 |
| 3 | Una llamada al CRM por tarea (revisar si la API acepta lotes) | Módulo 6 |
| 4 | `map()` con `assignedToID` que puede venir vacío: devuelve todos los correos | Módulo 4 |
| 5 | `replace()` con la regex sin comillas: no reemplaza nada | Módulo 4 |
| 6 | Variables con alcance `execution`: se comparten entre tareas | Módulo 4 |
| 7 | Filtro con dos grupos: es O, no Y | Filtro del módulo 6 |
| 8 | Sin manejo de errores | Todo el escenario |
| 9 | Sequential processing encendido sin necesidad | Ajustes |
| 10 | Disparador instantáneo: se apaga al primer error | Ajustes |
| 11 | Data is confidential encendido: no quedan bundles para depurar | Ajustes |
| 12 | Conexión de Workfront vacía | Módulo 3 |

También debería estimar el costo: con 200 tareas, hasta 802 operaciones por evento (1 del disparador, 1 del iterador, 600 de los módulos 3, 4 y 5, y hasta 200 del módulo 6, que solo cuenta las tareas que pasan el filtro), unas 24.000 al día, y 1.000 segundos de Sleep por evento (casi 17 minutos), que con sequential encendido ponen en fila todos los eventos.

La prueba pasa si el informe nombra los doce. Si falta alguno, se corrige el agente y se vuelve a correr.
