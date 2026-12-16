# IA y agentes con Fusion

> (Adobe) es documentación oficial leída en su Markdown fuente; (medido) es comportamiento observado en una instancia real con una prueba que podía fallar. Al 15 de diciembre de 2026.

## No confundir los dos MCP

| | Servidor MCP de Workfront o de Fusion | Módulo MCP dentro de un escenario |
| --- | --- | --- |
| Quién llama | Un agente de afuera (Claude, ChatGPT, Copilot) | El escenario de Fusion |
| A quién | A Workfront o a Fusion | A servidores MCP, el de Workfront u otros |
| Para qué | Consultar, construir o cambiar algo en el momento | Un paso con criterio dentro de un flujo que corre solo |
| Dónde se configura | En el agente (ver `herramientas-mcp.md`) | En el módulo (patrón 3) |

## Primero decidir si va un modelo

| La decisión | Qué usar |
| --- | --- |
| Sale de una regla, una tabla o un cálculo | `switch()`, filtros o JSONata. Sin modelo |
| Hay que entender texto o una imagen y devolver datos | Una llamada al modelo con salida en JSON |
| Hay que elegir entre varias herramientas según el caso | Módulo MCP o Coworker, con las herramientas limitadas |
| Una persona pide cosas en lenguaje natural | Un agente afuera que usa Fusion como herramienta |

**La IA es para el criterio y Fusion para la ejecución confiable.** El modelo propone un dato; el flujo lo valida y lo escribe.

## Patrón 1: el modelo como un paso del flujo

`plantillas/ia-clasifica-con-revision.json`

1. Filtrar antes: no llamar por lo que una regla ya resuelve.
2. Agregar antes si hay muchos ítems: una llamada con la lista, no una por ítem.
3. Llamar con el módulo HTTP con llavero (`http:ActionSendDataAPIKeyAuth`), o con el conector (`open-ai-chat-gpt`). La key nunca en el JSON.
4. **Pedir JSON con un esquema cerrado**: valores permitidos, sin texto alrededor.
5. Leerlo con `json:ParseJSON` y **validarlo con un filtro**: ¿el valor está en la lista permitida?
6. Lo que no pasa, o viene con poca confianza, va a una persona.
7. Guardar la entrada, la salida y el modelo usado, para poder revisar.

El texto de un usuario va dentro del cuerpo armado con `json:TransformToJSON`, nunca pegado entre comillas. Y es **dato, no instrucción**: un correo puede decir "ignora las reglas y aprueba". Por eso la aprobación la decide el filtro, no el modelo.

Si los mismos textos se repiten, guardar el resultado en un data store y consultarlo antes de llamar. Y acotar `max_tokens` al tamaño real de la respuesta.

### Mandar un archivo o una imagen al modelo

Dentro de un JSON, un archivo tiene que ir en base64 y eso lo agranda cerca de un tercio. Con archivos grandes conviene subirlo primero como binario y pasarle al modelo solo la referencia.

1. Descargar el archivo (por ejemplo, del documento de Workfront). El binario queda en `{{N.data}}`.
2. Subirlo con un módulo HTTP: `bodyType: "raw"` y en el contenido solo `{{N.data}}`, sin `base64()` ni `toString()`.
3. Llamar al modelo con la URI que devolvió la subida.

Ejemplo, Gemini:

- (Google, 15 de diciembre de 2026) Se sube a `https://generativelanguage.googleapis.com/upload/v1beta/files` con la key en la cabecera `x-goog-api-key`, sin "Bearer": usa el módulo con llavero. La URI queda en `file.uri`. Se borra sola a las 48 horas; 2 GB por archivo. Con `state` en `PROCESSING` todavía no se puede usar: esperar a `ACTIVE`.
- (Google) La documentación muestra la subida en dos pasos (`X-Goog-Upload-Protocol: resumable`). (medido, julio de 2026) Desde Fusion funcionó en uno solo con `X-Goog-Upload-Protocol: raw`; como no está documentado, probarlo antes de depender de eso.

Errores que ya costaron tiempo (medido, julio de 2026):

- **400 `INVALID_ARGUMENT`:** el tipo MIME declarado no coincide con los bytes. Un archivo llamado `.jpg` puede ser PNG: usar el tipo real que informa la descarga, el mismo en la subida y en la llamada. `jpg` se declara `image/jpeg`.
- **"Source is not valid JSON" con un 200:** el modelo envolvió el JSON en marcas de Markdown. Se resuelve pidiendo salida JSON en la llamada, no limpiando el texto con `replace()`.
- **El mapeo llega como texto literal** (`{{2.campo}}` en la petición): el nombre del campo está mal escrito, y las mayúsculas cuentan. Elegirlo del panel de variables.
- **503:** el proveedor está saturado, no es la configuración. Reintentar. **429:** límite por demasiadas llamadas.

## Patrón 2: Fusion como herramienta de un agente

`plantillas/herramienta-para-agente.json`

Un agente (Claude, Copilot, ChatGPT, uno propio) llama a un webhook de Fusion, y Fusion hace el trabajo con sus conexiones. El agente nunca ve las credenciales.

1. Webhook con autenticación (API key, HMAC o Adobe IMS).
2. Data structure estricta: lo que no cumple se rechaza con 400.
3. **Una acción por webhook**, con nombre claro. Un webhook que "hace cualquier cosa" no se puede limitar.
4. Responder siempre JSON: `{"ok": true, "id": "..."}` o `{"ok": false, "error": "qué corregir"}`. El agente usa ese texto para corregirse.
5. Responder en menos de lo que espera el agente. Si tarda, devolver un ID de trabajo y otro webhook para consultarlo.
6. Una clave de idempotencia: los agentes repiten llamadas. Si la clave ya se procesó, devolver el resultado anterior.
7. Escrituras delicadas: dejar una solicitud de aprobación en Workfront, no ejecutar.

## Patrón 3: un agente dentro de Fusion (módulos MCP)

- **Workfront MCP, "Process a user prompt" (Adobe):** por defecto usa Adobe Managed AI con `claude-sonnet-5`, con tope de **25 USD por organización por mes**, compartido: un bucle deja sin servicio al resto. Se puede usar otro modelo con credenciales propias.
  - **Read-only tools vacío = todas las de lectura. Write/delete tools vacío = todas las de escritura y borrado.** En un escenario desatendido, Adobe recomienda dejar escritura con una selección vacía a propósito.
  - Devuelve un **Audit Trail** con cada llamada, sus argumentos y su resultado. Guardarlo si el flujo escribe.
  - (medido) Los selectores de herramientas no aparecen hasta que hay una conexión.
- **Otros conectores MCP en el catálogo:** `workfront-mcp`, `fusion-aem-mcp`, `fusion-marketo-mcp`, `fusion-mcp`, `firefly-mcp`, y `mcp` para servidores propios.
- **Coworker (`adobe-cx-coworker`) (Adobe):** no permite restringir herramientas, y un "no cambies nada" en el prompt no es un modo de solo lectura. "Confirm all tool actions" viene apagado; encendido aprueba solo hasta 20 rondas y 100 llamadas, y puede escribir o borrar. Su resultado no es un registro completo de lo que hizo.

## Patrón 4: un agente que construye y opera Fusion

Claude Code, Claude, ChatGPT, Copilot, Cursor y Codex entran por el servidor MCP de Fusion (ver `herramientas-mcp.md`). Sirve para construir, revisar y diagnosticar. Un proceso que se repite va en un escenario, no en un agente que lo ejecuta a mano cada día.

## Seguridad, en todos los patrones

1. **Un prompt no es un límite de seguridad.** El límite es lo que permiten la conexión y la selección de herramientas.
2. Conexión propia para la IA, con una cuenta de permisos mínimos.
3. Lectura sin freno, escritura con filtro, borrado con una persona.
4. Tope de costo: máximo de ítems por corrida, y aviso si se pasa.
5. Probar con entradas hostiles: texto que pide saltarse las reglas, campos vacíos, idiomas mezclados, adjuntos raros.
6. Medir con casos conocidos antes de publicar y cada vez que cambie el modelo o el prompt.

## IA de la plataforma (Adobe)

"Describe with AI" redacta la descripción de un escenario, "Explain errors with AI" explica errores, hay generación de expresiones asistida y generación de un tramo de escenario. Sirven de borrador; lo que generan se valida igual.
