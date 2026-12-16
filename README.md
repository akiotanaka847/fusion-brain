# Fusion Brain

Un cerebro de **Adobe Workfront Fusion** para Claude Code. Construye flujos simples o complejos y los entrega en JSON listo para importar, o los desarrolla directamente en Fusion. Analiza blueprints y encuentra sus cuellos de botella, conecta APIs, integra agentes de IA, guía al desarrollador paso a paso, y **aprende** de lo que se le va enseñando.

---

## Instalar

Hace falta Claude Code (terminal o la pestaña Code de la app de escritorio), Python 3.9 o superior, y git.

```bash
claude plugin marketplace add akiotanaka847/fusion-brain
```

```bash
claude plugin install fusion-brain@fusion-brain
```

Reinicia Claude Code.

**Para que trabaje dentro de tu Fusion** (opcional). Cada persona entra con su propia cuenta de Adobe:

```bash
claude mcp add --scope user --transport http fusion-mcp https://mcp.fusion.adobe.com/mcp
```

```bash
claude mcp add --scope user --transport http workfront https://mcp.workfront.adobe.com/mcp/v1/workfront
```

Después, dentro de Claude Code, `/mcp` para iniciar sesión. Los administradores de Fusion y de Workfront deciden si se permite escribir.

| | Sin conexión | Con conexión |
| --- | --- | --- |
| Construir | Entrega el blueprint en JSON, revisado, con lo que hay que elegir al importar | Lo valida contra tu equipo, lo prueba en un escenario descartable y lo publica con tu aprobación |
| Analizar | El JSON que le pegues | Cualquier escenario tuyo, con sus ejecuciones y operaciones reales |
| Diagnosticar | Con lo que le cuentes | Lee ejecuciones, bundles, colas y conexiones |

**Actualizar:**

```bash
claude plugin marketplace update fusion-brain
```

```bash
claude plugin update fusion-brain@fusion-brain
```

Lo que el cerebro aprendió en tu máquina vive en `~/.fusion-brain` y no se pierde al actualizar.

---

## Usar

Habla normal; Claude lo activa solo cuando el tema es Fusion. O llámalo:

| Para | Escribe |
| --- | --- |
| Que te guíe | `/fusion-brain:fusion no sé cómo empezar` |
| Construir | `/fusion-brain:fusion cuando entre una solicitud, créala en el CRM y deja el ID en Workfront` |
| Analizar | `/fusion-brain:fusion analiza este blueprint, 200 ítems y 30 eventos al día` y pega el JSON |
| Conectar | `/fusion-brain:fusion conecta Fusion con una API que usa OAuth 2.0` |
| Agentes de IA | `/fusion-brain:fusion quiero que un agente cree solicitudes sin ver credenciales` |
| Diagnosticar | `/fusion-brain:fusion mi escenario corrió en verde y no escribió nada` |
| Enseñarle | `/fusion-brain:aprender` y el archivo, el texto o la lección |

---

## Cómo aprende

| Le das | Aprende |
| --- | --- |
| Un export de un escenario | Los módulos que usa, su versión y sus campos. Solo nombres: nunca valores |
| La respuesta de `fusion_apps_get` | Una app completa, con los campos obligatorios y sus opciones |
| Un documento, una reunión, un error resuelto | Las lecciones que sirven a otro, una por una, con su fuente |
| "Ponte al día con Adobe" | Baja la documentación oficial y dice qué cambió, también lo que Adobe **borró** |

Tres reglas lo mantienen confiable:

1. **Nada entra sin fuente.** Lo de Adobe lleva la página, lo probado lleva qué se probó, y lo que alguien contó queda "por verificar" hasta que se pruebe.
2. **No acumula contradicciones.** Si una nota se parece a otra, obliga a compararlas y a retirar la que ya no vale.
3. **No guarda lo que no debe.** Rechaza credenciales, URL de webhooks, correos, IDs y dominios de instancias. Los nombres de tus clientes no los puede adivinar: escríbelos en `~/.fusion-brain/privado.txt`, uno por línea, y también los rechaza. Esa lista no sale de tu máquina.

Lo aprendido queda en la máquina de cada quien. Para que le llegue a todo el equipo:

```bash
python3 plugins/fusion-brain/herramientas/cerebro.py aprender compartir --repo .
```

Eso deja los cambios listos en tu copia del repositorio, sin las apps propias de un cliente ni los campos que nombró una cuenta. Se revisan con `cerebro.py privado .`, que tiene que dar 0 hallazgos, y con `git diff`; se sube `version` en `plugins/fusion-brain/.claude-plugin/plugin.json` y se abre un pull request.

---

## Qué trae

| Ruta en `plugins/fusion-brain/` | Qué es |
| --- | --- |
| [`agents/fusion-experto.md`](plugins/fusion-brain/agents/fusion-experto.md) | El agente: cómo construir, analizar, diagnosticar, conectar, guiar y aprender |
| [`skills/`](plugins/fusion-brain/skills/) | Los comandos `/fusion-brain:fusion` y `/fusion-brain:aprender` |
| [`conocimiento/`](plugins/fusion-brain/conocimiento/) | Guías: blueprint, mapeo, plataforma, conexiones y APIs, Workfront, IA y agentes, servidores MCP |
| [`catalogo/modulos.json`](plugins/fusion-brain/catalogo/modulos.json) | 120 apps y 165 módulos de Fusion con sus nombres internos. 12 apps tienen todos sus campos |
| [`plantillas/`](plugins/fusion-brain/plantillas/) | Ocho blueprints para partir: webhook, programado, lote, paginación, cadena, IA con revisión, herramienta para un agente |
| [`herramientas/cerebro.py`](plugins/fusion-brain/herramientas/cerebro.py) | Validador de blueprints, catálogo, buscador de la documentación de Adobe y aprendizaje. Sin dependencias |

Se puede usar sin Claude:

```bash
python3 plugins/fusion-brain/herramientas/cerebro.py validar mi-blueprint.json --items 200 --eventos 30
```

## Qué tan probado está

- El validador se corrió sobre 179 blueprints que Fusion había aceptado: ningún falso error de estructura. Los errores que marcó eran fallos reales de esos flujos.
- Cada regla del validador tiene una prueba que la dispara ([`pruebas/`](pruebas/)).
- Las expresiones de las plantillas se probaron con el motor real de JSONata y entradas hostiles.
- **Las plantillas todavía no corrieron dentro de una instancia de Fusion.** Trátalas como cualquier flujo nuevo: prueba primero en un escenario descartable.
- El catálogo sale de una instancia; según tu licencia puede haber apps que no tengas.

```bash
python3 -m unittest discover -s pruebas
```

[`execution/eval-agente/`](execution/eval-agente/) tiene un blueprint con doce problemas plantados para comprobar que el agente los explica bien.

---

## Codex y otros agentes

Leen [`AGENTS.md`](AGENTS.md), que apunta al mismo cerebro: [`docs/instalar-cerebro-codex.md`](docs/instalar-cerebro-codex.md).

## Seguridad

El repositorio es público y solo lleva lógica: cómo se arma un flujo y cómo se comportan Fusion y Workfront. No entran credenciales, URL de webhooks, IDs, nombres de clientes o de personas, ni datos reales. Cada cambio pasa por un control automático que revisa todos los archivos. Nada se publica en Fusion sin aprobación explícita.

## Licencia

[MIT](LICENSE) © 2026 Akio Tanaka. La documentación de Adobe no está copiada aquí: cada quien la baja de los repositorios públicos de Adobe (`AdobeDocs`, licencia MIT).
