# Workfront para quien arma flujos

> (Adobe) es documentación oficial leída en su Markdown fuente; (medido) es comportamiento observado en una instancia real con una prueba que podía fallar. Al 15 de diciembre de 2026.

## El modelo en un minuto (Adobe)

Portafolio contiene programas y proyectos; programa contiene proyectos; proyecto contiene tareas, solicitudes y documentos; una tarea puede tener subtareas. Una tarea nunca vive fuera de un proyecto. Una solicitud (issue) entra por una cola, que es un proyecto publicado como buzón.

| Objeto | Código | Para qué aparece en un flujo |
| --- | --- | --- |
| Proyecto | `PROJ` | El contenedor del trabajo |
| Tarea | `TASK` | Trabajo planeado |
| Solicitud (issue) | `OPTASK` | Lo que entra por una cola |
| Documento y versión | `DOCU`, `DOCV` | Archivos; subir una versión no crea un documento |
| Asignación | `ASSGN` | Quién hace qué |
| Nota o comentario | `NOTE` | Avisos y conversación |
| Hora | `HOUR` | Tiempo registrado |
| Usuario, equipo, grupo | `USER`, `TEAMOB`, `GROUP` | Personas |
| Portafolio, programa, plantilla | `PORT`, `PRGM`, `TMPL` | Organización |
| Formulario y campo personalizado | `CTGY`, `PARAM` | En la API un formulario es una *category* y un campo es un *parameter* |
| Registro de Planning | `RECORD`, `RECORD_TYPE` | Workfront Planning |

Los códigos de estado se reparten en grupos: `NEW`, `INP`, `CUR`, `CPL`, `CLS` y los propios de cada grupo, que **equivalen** a uno de esos. Filtrar por equivalencia, no por código propio.

## Módulo del conector o llamada a la API

- `workfront-workfront:watchEvents`: disparador instantáneo. Es la primera opción cuando importa el momento.
- `workfront-workfront:watchRecords`: sondeo. Cuidado con documentos (ver abajo).
- `workfront-workfront:searchv3`, `createARecord`, `updateARecord`: legibles para quien mantiene el flujo. Seleccionar solo los campos necesarios.
- `workfront-workfront:custom`: cuando el módulo no llega (mover, compartir, conteos, acciones) o cuando inflaría el blueprint. La URL es relativa: `project/search`, `task/{{1.ID}}`, sin dominio ni versión.

## La API en lo que más se usa (Adobe)

| Necesidad | Cómo |
| --- | --- |
| Buscar | `GET {objeto}/search?campo=valor&campo_Mod=eq` |
| Modificadores | `eq`, `ne`, `gte`, `lte`, `isnull`, `notnull`, `contains`, `cicontains`, `in`, `between` (con `campo_Range`) |
| Varias condiciones con O | `OR:1:campo=valor&OR:1:campo_Mod=eq&OR:2:...`; los filtros no se heredan entre niveles |
| Elegir campos | `fields=name,status,owner:name,DE:Mi campo`; `*` trae todos; hasta 4 niveles de profundidad |
| Campos personalizados | `DE:<nombre>` o `parameterValues` para todos |
| Contar sin traer filas | `GET {objeto}/count?...`: más rápido y sin errores de paginación |
| Totales agrupados | `GET hour/report?project:name_1_GroupBy=true&hours_AggFunc=sum` |
| Crear, editar, borrar | `POST {objeto}`, `PUT {objeto}/{id}`, `DELETE {objeto}/{id}` |
| Copiar | `POST project?copySourceID=<id>&name=...` |
| Acciones | `PUT {objeto}/{id}/<acción>`, por ejemplo `move`, `calculateTimeline` |
| Agregar un permiso sin borrar los demás | `PUT {objeto}/{id}/share?accessorID=...&accessorObjCode=USER&coreAction=VIEW` |
| Crear o editar en lote | hasta 100 objetos por llamada |

**Límites (Adobe):** 100 resultados por defecto, 2.000 como máximo por llamada, 50.000 objetos contando los anidados, URL de hasta 8.892 bytes. Los nombres de campo y los sufijos `_Mod` y `_Range` distinguen mayúsculas.

**Editar una colección la reemplaza entera (Adobe):** un `PUT` es parcial en los campos sueltos, y total en las colecciones (asignaciones, reglas de acceso). Para tocar una asignación, `PUT` sobre la asignación.

**Versiones (Adobe):** cada versión dura 3 años. La v22 es de mayo de 2026. La v20, que usa el conector Legacy, termina con el release 28.4 (abril de 2028).

**Autenticación fuera de Fusion:** ver `conexiones.md`. Entrar por `/login` con usuario y clave ya no existe, y Adobe no recomienda API keys para integraciones nuevas.

## Suscripciones a eventos (Adobe)

Es lo que hay debajo de Watch Events.

- Operadores de filtro: `eq`, `ne`, `gt`, `gte`, `lt`, `lte`, `contains`, `containsOnly`, `notContains`, `change`, y `state`.
- Si el destino falla, Workfront reintenta hasta 11 veces durante 48 horas.
- Una URL queda **deshabilitada** con más de 70 % de fallas sobre 100 intentos o con 2.000 fallas seguidas; sigue probando cada 10 minutos. Queda **congelada** con más de 2.000 fallas seguidas y 72 horas sin éxito, o con 50.000; de ahí solo sale a mano, por API.
- Crear una suscripción por API exige ser administrador del sistema.

## Webhooks y Watch Events

- (Adobe) Desde el 23 de agosto de 2026, todo Watch Events de Workfront tiene seguridad por `authToken` activada por defecto, incluidos los existentes. Se puede apagar por webhook si rompe una integración.
- (Adobe) Desde el 1 de octubre de 2026 las URL de webhook terminan en el dominio `adobe.com`. (medido) El host viejo `hook.app.workfrontfusion.com` sigue respondiendo con el mismo token; algunos webhooks registran las dos URL y otros solo la vieja aunque la interfaz muestre la nueva, y la página de Adobe para listas de permitidos sigue nombrando los dominios viejos. Si una integración deja de recibir, revisa las dos.
- (Adobe) Watch Events: "New state" dispara cuando un campo **llega** a un valor; "Old state", cuando **deja** ese valor. Los filtros de un webhook existente no se editan: se borra y se crea otro. "New and updated records" crea dos suscripciones.
- (Adobe) "Exclude events made by this connection" evita que el escenario se dispare con sus propios cambios. (medido) Venía marcado por defecto: un documento que sube la misma conexión no dispara nada.
- (Adobe) Workfront descarta notificaciones duplicadas por `x-event-id` durante una hora, por webhook.
- (medido) La API no crea webhooks de Workfront: se crean en la interfaz. Clonar uno de Workfront copia su suscripción y deja dos webhooks atados a ella; crea uno nuevo. Clonar un `gateway:CustomWebHook` sí da uno independiente.
- (medido) Un escenario instantáneo procesa los eventos con unos minutos de retraso después de publicarlo; una ejecución en curso aparece sin estado ni duración. Mira la cola y la lista de ejecuciones antes de concluir que "no se disparó".

## Conector de Workfront (Adobe)

- Hay un conector nuevo, "Workfront", y el anterior, "Workfront (Legacy)", que usa la API v20 y funciona **hasta el release 28.4 (abril de 2028)**. Lo nuevo va con el conector nuevo.
- Las conexiones creadas antes del 5 de noviembre de 2026 siguen funcionando; para pasarlas al inicio de sesión de Adobe, se reautorizan. Para Server-to-Server y la fecha límite de las aplicaciones OAuth2, ver `conexiones.md`.
- Si un módulo no muestra campos recientes, es caché: espera una hora. Un 429 de Workfront no desactiva el escenario; produce una pausa corta.
- Con objetos de muchos campos, selecciona solo los necesarios o usa la llamada a la API, para no inflar el blueprint.

## La API de Workfront desde Fusion (medido)

Con `workfront-workfront:custom` (versión de la API v22 en lo que sigue):

- **Parámetros:** en `qs` cada parámetro va con `key`; con `name`, Workfront los ignora y responde 200 con los campos por defecto. Una clave repetida en `qs` manda **solo el último valor**: un filtro con varios valores va en la URL (`optask/search?projectID=A&projectID=B&projectID_Mod=in`) y el resto en `qs`.
- **Colecciones que un PUT reemplaza entera**: `categoryParameters` de un formulario (`ctgy`), `userGroups` de un usuario, `accessRules` propias de un objeto (las heredadas no se tocan). Para "agregar" hay que leer, unir y escribir todo, y verificar comparando conjuntos (`sort(distinct(add(antes; nuevo)))`).
- **Formularios:** prueba en una copia (`POST ctgy?copySourceID=<id>` con cuerpo `{"name": ...}`). La fórmula de un campo calculado va en `customExpression` del `CTGYPA`. No mandes `updateCalculatedValues`, que recalcula lo guardado. Las reglas de visualización viven en `categoryCascadeRules`.
- **Mover:** `PUT optask/{id}/move` exige cuerpo JSON `{"projectID": "<destino>"}`; vacío da 422.
- **Lectura de campos:** con `fields=parameterValues` los campos personalizados llegan dentro de `parameterValues`, no sueltos. Texto con formato llega como HTML simple. Un campo de usuario (Internal lookup) llega como `{ID, objCode, name}`. Fecha `AAAA-MM-DD`, selección múltiple como lista, número como `12.0`, y un campo vacío no aparece.
- **Fechas:** Fusion convierte las fechas ISO en objetos fecha y `substring()` sobre ellas devuelve basura sin error. Las fechas de búsqueda por rango se comparan en UTC.
- **Filtros útiles:** `$$TODAY`, `$$TODAY+45d`, `$$TODAYbm-1m`; `DE:<campo>_Mod=between`; `statusEquatesWith=CLS` en vez de listar estados propios. `extRefID_Mod=isnull` no encuentra un `""`. `EXISTS:` da 422. `document/search` no acepta `entryDate`: usa `lastUpdateDate`.
- **Al crear:** `enteredByID` se ignora; un estado que el grupo no tiene se cambia a NEW sin error; los estados propios son por grupo. Crear una solicitud en un proyecto le aplica su enrutamiento y su aprobación: las de prueba van a un proyecto aparte.
- **Avisos:** una asignación creada por la API **no notifica**. Una nota con `"tags":[{"objID":"<usuario>","objObjCode":"USER"}]` sí. (Adobe) Etiquetar a alguien le da permiso de ver el objeto, y los etiquetados en el comentario que abre un hilo reciben por correo las respuestas.
- **Documentos:** el nombre no trae la extensión (`currentVersion:ext` al buscar, `fileExtension` al bajar), y Workfront renombra el documento con el nombre de archivo de la última versión. Se borran con `workfront-workfront:Delete`; (Adobe) uno borrado solo lo restaura un administrador dentro de 30 días.
- **Personas:** confirma a un usuario por su correo, no por el nombre: hay cuentas compartidas o de sistema con nombres de personas.
- **Membresía de grupos:** `POST USRGPS` da 422; se escribe en el usuario (`PUT user/{ID}` con `userGroups` completo, conservando `ID` e `isOwner` de cada membresía).
