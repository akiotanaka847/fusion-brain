# El blueprint: cómo escribir un JSON que Fusion acepta

> Formato leído en 179 blueprints que Fusion aceptó (creados, publicados o exportados de una instancia real, entre octubre y diciembre de 2026). Lo que dice (Adobe) viene de la documentación oficial.

## Esqueleto

```json
{
  "name": "Verbo y objeto, hasta 120 caracteres",
  "flow": [],
  "metadata": {
    "instant": true,
    "version": 1,
    "scenario": {
      "roundtrips": 1, "maxErrors": 3, "autoCommit": true, "autoCommitTriggerLast": true,
      "sequential": false, "confidential": false, "dataloss": false, "dlq": false
    },
    "designer": { "orphans": [] }
  }
}
```

- `instant`: true con webhook, Watch Events o `chain:ChainReceiver`; false con sondeo u horario.
- `roundtrips`: ciclos por corrida. `maxErrors`: errores seguidos antes de apagarse. `dlq`: guardar ejecuciones incompletas. `sequential`, `confidential`, `dataloss`: los ajustes del mismo nombre.
- El horario **no** va en el blueprint: se pone aparte (`scheduling`).

## Módulo

```json
{
  "id": 3,
  "module": "app:Modulo",
  "version": 2,
  "parameters": { "connection": null },
  "mapper": { "campo": "{{1.dato}}" },
  "metadata": { "designer": { "x": 600, "y": 0, "name": "Qué hace este paso" } },
  "filter": { "name": "Solo las activas", "conditions": [[ { "a": "{{1.estado}}", "b": "INP", "o": "text:equal" } ]] },
  "onerror": [ { "id": 30, "module": "builtin:Ignore", "version": 1, "mapper": null, "metadata": { "designer": { "x": 600, "y": 300 } } } ]
}
```

- `id` único en todo el escenario, también dentro de rutas y de `onerror`.
- `parameters` es lo fijo (conexión, webhook, opciones); `mapper` es lo que se mapea. **Cuál campo va en cuál sale de** `modulos ver app:Modulo`.
- Conexiones: `parameters.connection` en los conectores nuevos, `parameters.account` en OAuth de HTTP, `parameters.hook` en webhooks, `key` o `auth` en los de llavero. En null para importar, y se eligen en la interfaz.
- `x` avanza de 300 en 300; una ruta nueva baja 150 o más.

## Referencias

- `{{3.campo}}`, con punto para anidar: `{{3.body.data}}`. Un nombre con espacios o que empieza con número va entre acentos graves: ``{{3.`Mi campo`}}``.
- Primer elemento de una lista: `{{get(3.body.data; 1)}}`. De cada elemento, un campo: `{{map(3.lista; "nombre")}}`.
- Solo se puede usar un módulo que está **antes en el mismo camino**. De una ruta a otra no se ve nada: pasar el dato con una variable (`util:SetVariables` y `util:GetVariable2`, alcance `roundtrip`).
- El texto se concatena poniendo las piezas juntas, sin `+`. Los argumentos de una función se separan con `;`.

## Filtros

`conditions` es una lista de grupos. Dentro de un grupo es **Y**; entre grupos es **O**.

Operadores vistos en uso: `exist`, `text:equal`, `text:equal:ci`, `text:contain`, `text:contain:ci`, `text:endwith`, `text:pattern`, `number:equal`, `number:greater`, `number:greaterorequal`, `number:less`, `boolean:equal`. `exist` no lleva `b`.

## Router

```json
{ "id": 4, "module": "builtin:BasicRouter", "version": 1, "mapper": null,
  "parameters": { "else": 1 },
  "metadata": { "designer": { "x": 900, "y": 0 } },
  "routes": [ { "flow": [] }, { "flow": [] } ] }
```

- Es siempre **lo último de su flujo**. Lo que iría "después" es otra ruta: corren en orden, una tras otra, para cada bundle.
- El filtro de una ruta vive en su **primer módulo**.
- `parameters.else` es el índice (desde 0) de la ruta de respaldo: la que corre si ninguna otra pasó.

## Iterar y agregar

- Iterador: `builtin:BasicFeeder` con `mapper.array`. Repetidor: `builtin:BasicRepeater` con `start`, `repeats`, `step` y contador `{{N.i}}`.
- Agregador: `builtin:BasicAggregator` (lista), `util:TextAggregator` (texto), `archive:PackAggregator` (zip). Todos con `parameters.feeder` = id del módulo donde empezó la repetición.
- `util:TextAggregator` con separador propio: `"rowSeparator": "other", "otherRowSeparator": "..."`.
- Un módulo de búsqueda también entrega un bundle por resultado: lo que sigue se repite, igual que con un iterador.

## Errores

`onerror` es una lista de módulos colgada del módulo que protege, y termina en una directiva: `builtin:Resume`, `builtin:Ignore`, `builtin:Break`, `builtin:Commit` o `builtin:Rollback`. Fusion **ignora** la clave `errorHandler`, y `builtin:ErrorHandler` no existe (medido).

## Cadenas

Padre: `chain:ChainCaller` con `parameters.chain` (id del hijo) y `parameters.fireForget`. Hijo: empieza en `chain:ChainReceiver` y termina en `chain:ChainRespond`, los dos con `parameters.type` (id de la data structure). Los campos del `mapper` son los de esa data structure, que se crea en la interfaz.

## Nombres que Fusion rechaza (medido)

| No existe | Es |
| --- | --- |
| `builtin:BasicIterator` | `builtin:BasicFeeder` |
| `builtin:ErrorHandler` | la lista `onerror` |
| `workfront:searchv3` | `workfront-workfront:searchv3` |
| `workfront:ActionIssue`, `workfront-workfront:create` | `workfront-workfront:createARecord` |
| apps `microsoft-365-excel`, `microsoft-365-sharepoint` | `microsoft-excel`, `microsoft-sharepoint` |

Un identificador que aparece en un archivo, en un blog o en un blueprint de otra plataforma no prueba nada. Prueba el catálogo (`modulos ver`), un export o el validador de Fusion.

## Trampas de módulos (medido)

- `BasicFeeder` sobre un arreglo de arreglos entrega cada fila sin `__IMTINDEX__`: usar `BasicRepeater` con contador. Sobre una lista de textos sueltos, el bundle no trae la clave `value`: iterar objetos.
- Un agregador emite `{"array": []}` aunque no le llegue nada: siempre hay un bundle sobre el cual decidir.
- `archive:UnpackAction` entrega en `path` la **carpeta**, y vale `"."` en la raíz. Ruta completa: `{{if(2.path = "."; emptystring; 2.path)}}{{if(2.path = "."; emptystring; "/")}}{{2.name}}`.
- `workfront-workfront:custom` usa `key` en `qs` y `headers`; los módulos `http:` usan `name`.
- `microsoft-excel:makeApiCall` codifica la URL por su cuenta: sin `encodeURL()`, y la hoja por su ID.
- `microsoft-excel:getAnWorkbook` solo busca en el OneDrive personal; para bibliotecas de sitio, `onedrive:downloadAFile` con `select: site`, `site` y `drive`.
- `onedrive:uploadAFile` con `"enter": "path"` crea las carpetas que falten y reutiliza las que existen.
- `gateway:WebhookRespond` devuelve binario si `body` es un búfer.

## Importar

Escenario nuevo, menú de tres puntos, **Import Blueprint**. Importar sobre un escenario existente lo **reemplaza**. Después se eligen conexiones y webhooks módulo por módulo. Límites (Adobe): 5 MB como máximo, mejor menos de 3.
