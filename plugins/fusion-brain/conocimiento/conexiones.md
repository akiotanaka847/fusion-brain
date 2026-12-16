# Conexiones y APIs: cómo conectar Fusion con cualquier cosa

> (Adobe) es documentación oficial leída en su Markdown fuente; (medido) es comportamiento observado en una instancia real con una prueba que podía fallar. Al 15 de diciembre de 2026.

## Qué camino elegir

Ir de arriba hacia abajo y parar en el primero que sirva:

1. **Hay conector con el módulo que hace falta.** `modulos buscar <app>`. Es lo más simple: Fusion maneja la autenticación y la paginación.
2. **Hay conector, pero no el módulo.** Usar su llamada libre a la API con la misma conexión: `workfront-workfront:custom`, `microsoft-excel:makeApiCall`, `onedrive:makeApiCall`, `microsoft-sharepoint:makeApiCall`.
3. **No hay conector.** Módulo HTTP según la autenticación de la API (tabla de abajo).
4. **El otro sistema llama a Fusion.** Webhook propio (`gateway:CustomWebHook`).
5. **El otro sistema tiene servidor MCP y la tarea es de criterio, no de pasos fijos.** Ver `ia-y-agentes.md`.

## Módulo HTTP según la autenticación (Adobe, campos verificados en el catálogo)

| La API pide | Módulo | Dónde va la credencial |
| --- | --- | --- |
| Nada, o un token que ya calculó el flujo | `http:ActionSendData` | No lleva |
| API key en cabecera o en la URL | `http:ActionSendDataAPIKeyAuth` | `parameters.auth`, del llavero. Se elige si va en header o query y con qué nombre (por ejemplo `X-API-Key`) |
| Usuario y contraseña | `http:ActionSendDataBasicAuth` | `parameters.key`, del llavero |
| OAuth 2.0 | `http:ActionSendDataOAuth` | `parameters.account`, una conexión |
| JWT firmado | `http:ActionSendDataJWT` | `parameters.account`, una conexión JWT (HS, RS, PS o ES) |
| Certificado de cliente | `http:ActionSendDataClientCertAuth` | `parameters.auth`, del llavero |
| Producto de Adobe sin conector propio | Adobe Authenticator (`adobe-authenticator`) | Su conexión; Adobe lo recomienda sobre HTTP |

Todos son versión 3 y comparten los mismos campos: `url`, `method`, `headers` y `qs` (listas de `{name, value}`), `bodyType`, `contentType`, `data`, `parseResponse`, `timeout`, `retryCount`.

**Reglas para cualquier llamada HTTP:**

- **La credencial nunca va en `headers`, `qs` ni `url`.** Un blueprint se exporta y se comparte, y con la credencial adentro la lleva puesta. El validador lo marca como error.
- `handleErrors: true` ("Evaluate all states as errors"). Apagado, un 400 o un 500 pasa como éxito.
- `parseResponse: true` si la respuesta es JSON; los datos quedan en `{{N.data...}}`, el código en `{{N.statusCode}}`.
- `contentType: "application/json"` con `bodyType: "raw"`. Si el cuerpo lleva texto libre de un usuario, armarlo con `json:TransformToJSON` o `json:CreateJSON`: una comilla en el texto rompe un JSON escrito a mano.
- Una operación suele cortarse a los 40 segundos (Adobe). Si la API tarda más: pedir el trabajo, guardar el ID, y recibir el resultado por webhook o consultarlo después.
- Reintentos ante 429 o 5xx: `retryCount` y `additionalRetryStatusCodes` del propio módulo, antes de armar nada con Sleep.

## OAuth 2.0 paso a paso (Adobe)

1. En el servicio destino, crear una aplicación OAuth. Dirección de retorno:
   - América y APAC: `https://app.workfrontfusion.com/oauth/cb/oauth2`
   - EMEA: `https://app-eu.workfrontfusion.com/oauth/cb/oauth2`
   - (medido) Si el servicio rechaza el `redirect_uri`, copiar el que aparece en la barra de direcciones al autorizar.
2. Guardar Client ID y Client Secret, y buscar en la documentación la Authorize URI, la Token URI, los scopes y **con qué se separan** (coma o espacio). Un separador equivocado da "invalid scope".
3. En el módulo `http:ActionSendDataOAuth`: Connection, Add. Elegir tipo de ambiente (producción o no), cuenta de servicio o personal, y el flujo.
4. Fusion manda el client ID y el secreto en el cuerpo (`client_secret_post`). Si el servicio solo acepta `client_secret_basic`, este módulo puede no servir: probarlo antes de diseñar alrededor.

**Lo que el módulo no soporta (Adobe):** Client Credentials y Resource Owner Password. Para client credentials hay dos salidas: un conector con conexión de aplicación (Power BI y Jira tienen; SharePoint, solo para su llamada a la API), o pedir el token en un paso con un módulo con llavero y usarlo en el siguiente. La segunda deja el token en el historial: encender "Data is confidential" cuando el flujo esté probado.

**Microsoft Graph (Adobe):** registrar la aplicación en Microsoft, permisos **delegados**, siempre con `offline_access` y `openid` además de los que haga falta. Sin `offline_access` no hay token de refresco y la conexión muere en una hora.

**Google:** proyecto propio en Google Cloud con pantalla de consentimiento. Para Gmail y Drive la dirección de retorno es otra: `https://app.workfrontfusion.com/oauth/cb/google-restricted`.

## Conectar Workfront

### Desde un módulo de Fusion (Adobe)

- **Con la cuenta de Adobe** ("Adobe Workfront auth connection"): nombre de la instancia (en `https://ejemplo.my.workfront.com` es `ejemplo`), lane (`my`, `preview`...), Host prefix `origin`. El escenario actúa con los permisos de esa persona.
- **Server-to-Server**: con client ID y secreto de una aplicación, sin persona detrás. Es la indicada para procesos que tienen que sobrevivir a que alguien se vaya.
- Las conexiones creadas antes del 5 de noviembre de 2026 siguen funcionando.

### Integraciones propias contra la API de Workfront: fecha límite (Adobe)

**El servicio OAuth2 propio de Workfront (Setup, System, OAuth2 Applications) se retira:**

| Fecha | Qué pasa |
| --- | --- |
| 1 de noviembre de 2026 | Ya no se pueden crear aplicaciones OAuth2 nuevas en Workfront |
| 1 de febrero de 2027 | Las existentes dejan de funcionar. Adobe dice que no habrá prórroga |

El reemplazo es **Adobe Developer Console**: crear un proyecto en `developer.adobe.com`, agregar la API "Adobe Workfront", elegir "Server-to-Server", tomar client ID y secreto. Eso crea en Workfront el usuario técnico `techacct`, con permisos de Contributor: hay que subirle el nivel de acceso según lo que vaya a hacer. Lo hace un administrador de la organización de Adobe.

**No es cambiar una credencial por otra:** la aplicación "Machine to Machine" vieja usaba JWT con llave privada, y la nueva usa client credentials. Hay que cambiar el código de autenticación.

**Contradicción sin resolver entre dos páginas de Adobe (al 15 de diciembre de 2026):** la página de los módulos de Workfront en Fusion todavía manda a buscar el client ID de la conexión Server-to-Server en "OAuth2 Applications" de Setup, que es justo lo que se retira. Antes de crear una conexión Server-to-Server nueva, confirmar con Adobe o probar con una credencial de Developer Console.

Página: `help/quicksilver/administration-and-setup/configure-integrations/migrate-oauth2-to-developer-console.md` (repositorio `AdobeDocs/workfront.en`).

## Que otro sistema llame a Fusion: webhooks propios

1. Módulo `gateway:CustomWebHook`. El webhook se crea en la interfaz (Add) o clonando uno propio con `fusion_hooks_clone`.
2. **Protegerlo.** La URL sola es una credencial débil. Autorización disponible (Adobe): API key (es la opción por defecto de los webhooks nuevos), Basic, firma HMAC, certificado de cliente (mTLS), Adobe IMS con clientes y scopes permitidos. HMAC es la mejor cuando el otro sistema firma sus avisos.
3. **Definir la data structure** para que los campos aparezcan en el mapeo. Con ella, un dato inválido se rechaza con 400 antes de gastar operaciones.
4. Acepta query string, formulario y JSON (con `Content-Type: application/json`).
5. **Responder** con `gateway:WebhookRespond` (`status`, `headers`, `body`) si el otro lado necesita el resultado. Sin ese módulo contesta "Accepted" enseguida. Hay 5 minutos como máximo; después Fusion contesta "200 Accepted" sin resultado.
6. Poner `Content-Type: application/json` en la respuesta y armar el cuerpo con `json:TransformToJSON`.
7. Responder también en la ruta de error, con un 4xx o 5xx: si no, el otro sistema cree que salió bien.
8. "Allowed Origins" limita qué sitios lo llaman desde un navegador (CORS). No reemplaza a la autenticación.

Límites: 100 peticiones por segundo, 5 MB por mensaje, 100.000 eventos en cola.

## Paginar una API

- **Con total conocido:** una llamada para el total, `builtin:BasicRepeater` con `repeats = ceil(total / tamaño)`, `start = 0` y `step = tamaño`: así el contador `{{N.i}}` ya es el `offset`, sin cuentas en el mapeo.
- **Con cursor o "siguiente página":** no hay un ciclo "mientras". Se fija un máximo de vueltas con el Repeater, se guarda el cursor en una variable y un filtro corta cuando viene vacío. Si puede haber muchas páginas, una página por corrida con el cursor en un data store.
- **Workfront:** 100 resultados por defecto y 2.000 como máximo (`$$LIMIT`), `$$FIRST` para saltar. **Siempre con `ID_Sort=asc`**: sin orden, la paginación repite y pierde registros (Adobe).

## Checklist antes de dar una conexión por buena

1. Una lectura simple responde (por ejemplo, "quién soy" o listar un elemento).
2. **Una escritura real en un lugar de prueba funciona**, y se verifica leyendo. Los permisos que muestra la conexión no predicen lo que permite el token (medido).
3. Es de una cuenta de servicio si el proceso es del equipo: cuando la persona rota, el flujo se cae.
4. Está en el equipo correcto: las conexiones son de un equipo y la interfaz no las copia a otro (medido).
5. Se sabe cuándo vence (`fusion_connections_search`, campo `expire`) y quién la reautoriza. `invalid_grant` se arregla reautorizando en la interfaz.
6. Está marcado el ambiente (producción o no). Es informativo: Fusion no impide usar la equivocada (Adobe).
7. Se conoce el límite de llamadas de la API y qué responde al pasarlo. Algunas devuelven el mismo 429 por tasa que por falta de saldo.
