# Operar Fusion y Workfront por sus servidores MCP

> (Adobe) es documentación oficial leída en su Markdown fuente; (medido) es comportamiento observado en una instancia real con una prueba que podía fallar. Al 15 de diciembre de 2026.

## Servidor MCP de Fusion (Adobe)

- URL: `https://mcp.fusion.adobe.com/mcp`. En Claude Code: `claude mcp add --transport http fusion-mcp https://mcp.fusion.adobe.com/mcp`, después `/mcp` para iniciar sesión con la cuenta de Adobe.
- Actúa como la persona, con su rol de organización y de equipo. No devuelve secretos de conexiones, solo metadatos. Las acciones destructivas piden confirmación.
- Los administradores de la organización permiten o no las herramientas de lectura y las de escritura (Organization, Change details, MCP preferences). Si puedes leer pero no escribir, es eso o tu rol en el equipo.
- Cambiar de organización en la sesión: `fusion_orgs_list` y `fusion_orgs_set`.
- Herramientas que documenta Adobe:
  - Organización y equipos: `fusion_orgs_list`, `fusion_orgs_set`, `fusion_organizations_get`, `fusion_teams_list`, `fusion_users_get_me`, `fusion_users_list`.
  - Escenarios: `fusion_scenarios_list`, `fusion_scenarios_get` (con blueprint), `fusion_scenarios_get_link`, `fusion_scenarios_getDependencies`, `fusion_scenarios_dependents`, `fusion_scenarios_validate_blueprint`, `fusion_scenarios_create`, `fusion_scenarios_clone`, `fusion_scenarios_update` (horario, activar, restaurar), `fusion_scenarios_execute`, `fusion_scenarios_delete`.
  - Versiones y carpetas: `fusion_scenario_versions_list`, `fusion_scenario_versions_get`, `fusion_scenario_versions_create`, `fusion_folders_*`.
  - Ejecuciones y operaciones: `fusion_executions_list` (`status==3` errores, `status==2` advertencias), `fusion_executions_get`, `fusion_operations_get`, `fusion_operations_summary_by_org`.
  - Conexiones y llaves: `fusion_connections_search` (filtra por `expire`), `fusion_connections_get`, `fusion_keys_search`.
  - Webhooks y colas: `fusion_hooks_list`, `fusion_hooks_get`, `fusion_hooks_dependencies`, `fusion_hooks_clone`, `fusion_hooks_dependents`, `fusion_queue_stats`, `fusion_queue_list`, `fusion_queue_get`, `fusion_hook_queue_delete`.
  - Data stores: `fusion_datastores_list`, `fusion_datastores_get`, `fusion_data_list`, `fusion_data_structures_search`, `fusion_data_structures_get`.
  - Auditoría: `fusion_activity_logs_list`, `fusion_activity_logs_export`.
- (medido) La conexión expuso además `fusion_apps_list`, `fusion_apps_info_list`, `fusion_apps_get`, `fusion_rpcs_execute`, `fusion_executions_get_details`, `fusion_executions_get_bundles` y `fusion_connections_clone`. Úsalas si aparecen; no prometas que existen.

Trampas (medido):

- Dos llamadas en paralelo pueden dar `429050 Too many requests`, y las demás del lote fallan con `Unknown tool`: llama de a una.
- `fusion_scenarios_execute` corta por tiempo cerca del minuto, pero la ejecución sigue: búscala en `fusion_executions_list`. (Adobe) No sirve para escenarios instantáneos.
- El listado de bundles de una ejecución larga se cortó sin cursor de página siguiente: pide por tramos de `operation`.
- En `fusion_apps_info_list`, el operador `~` no acepta alternancia ni flags: `name~(openai|mcp)` da 0 sin error. Valida con un filtro simple que tenga que dar resultados. Los nombres internos no son los de la interfaz: la app de OpenAI es `open-ai-chat-gpt`.
- `fusion_apps_list` omite lo que la licencia no permite: lo que no aparece no está disponible.

## Servidor MCP de Workfront (Adobe)

- URL: `https://mcp.workfront.adobe.com/mcp/v1/workfront`. En Claude Code: `claude mcp add --transport http workfront https://mcp.workfront.adobe.com/mcp/v1/workfront`. Con `?toolsets=core,comment-stream` carga menos herramientas.
- El administrador de Workfront lo habilita en System Preferences: herramientas de lectura (encendidas por defecto) y de escritura (apagadas por defecto).

Trampas (medido):

- Sus herramientas de creación no crean formularios ni campos personalizados: eso va por el diseñador o por la API desde Fusion (ver `workfront.md`).
- La actualización no devuelve los campos personalizados que escribe: verifica leyendo.
- Las búsquedas tienen rezago: un minuto después de un cambio pueden mostrar el valor viejo. La verdad se lee con un GET a la API.
- Con una respuesta muy grande, el resultado se guarda en un archivo con otro formato (fechas `M/D/YY`, estados por etiqueta, selección múltiple unida por comas).
- Una agregación con columna de agrupación devuelve un total global: para contar por categoría, una consulta filtrada por valor.

## La interfaz de Fusion desde un navegador manejado por un agente (medido)

- Fusion corre en un iframe dentro de Experience Cloud: las herramientas que leen la página principal no ven la app. Se trabaja por coordenadas con una captura después de cada paso.
- Los `select` nativos no se ven ni responden a la carga de formularios: clic en la etiqueta del campo y escribir la inicial de la opción.
- Para cambiar el texto de un módulo: foco en el campo, `cmd+a` y escribir el texto exacto; los `{{...}}` escritos se convierten en referencias de mapeo.
- La sesión de Experience Cloud no autentica la API de Workfront desde el navegador: para leer la API, ve por Fusion.
