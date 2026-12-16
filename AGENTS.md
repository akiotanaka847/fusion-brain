# Fusion Brain: instrucciones para agentes

> Codex, Cursor, Gemini CLI y otros agentes leen este archivo al abrir el repositorio. Claude Code lo carga desde `CLAUDE.md`, que solo lo importa: hay una sola copia.

## Si vas a trabajar con Fusion

Lee completo [`plugins/fusion-brain/agents/fusion-experto.md`](plugins/fusion-brain/agents/fusion-experto.md) y trabaja con sus reglas. Donde dice `${CLAUDE_PLUGIN_ROOT}`, es la carpeta `plugins/fusion-brain` de este repositorio. Las herramientas de ahí corren igual:

```bash
python3 plugins/fusion-brain/herramientas/cerebro.py estado
```

Para enseñarle algo al cerebro, sigue [`plugins/fusion-brain/skills/aprender/SKILL.md`](plugins/fusion-brain/skills/aprender/SKILL.md).

**Regla inviolable:** nada en producción sin aprobación explícita.

## Si vas a cambiar el cerebro

```
plugins/fusion-brain/
├── agents/fusion-experto.md    cómo trabaja el agente (corto: se lee entero cada vez)
├── skills/                     los dos comandos
├── conocimiento/               guías por tema, se leen cuando hacen falta
│   └── aprendido.json          notas del equipo; se escribe con la herramienta, no a mano
├── catalogo/modulos.json       módulos de Fusion; se escribe con la herramienta, no a mano
├── plantillas/                 blueprints para partir
└── herramientas/cerebro.py     validador, catálogo, documentación de Adobe y aprendizaje
pruebas/                        python3 -m unittest discover -s pruebas
execution/eval-agente/          blueprint con doce problemas plantados
docs/                           introducción a Workfront y a Fusion, y recursos de estudio; si contradice al plugin, manda el plugin
directives/                     protocolo de trabajo del repositorio
```

- Un dato nuevo va a la guía de su tema, con su origen: (Adobe) si está en la documentación y se leyó en la fuente, (medido) si se probó. Con fecha si puede cambiar.
- Una regla nueva del validador necesita su caso en `pruebas/test_cerebro.py`.
- Una plantilla nueva pasa `validar` sin errores ni avisos, y se agrega a la tabla del agente.
- Después de cualquier cambio: correr las pruebas y subir `version` en `plugin.json`. Sin eso, quien ya lo instaló no recibe la actualización.
- Solo lógica de Fusion y de Workfront. Ni credenciales, ni URL de webhooks, ni IDs, ni nombres de clientes o de personas, ni procesos internos de un equipo: el repositorio es público.
- Antes de subir: `python3 plugins/fusion-brain/herramientas/cerebro.py privado .` tiene que dar 0 hallazgos. La misma revisión corre en las pruebas. Un dominio nuevo se agrega a mano a la lista de `pruebas/test_cerebro.py`.
