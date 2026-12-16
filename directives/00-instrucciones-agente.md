# Instrucciones para el Agente

> **Estatus:** directiva fundacional (protocolo de operación). Son mi conjunto de instrucciones y
> **deben preservarse y mejorarse con el tiempo** — no usarse de manera improvisada y luego descartarse.
> Es la directiva #00 porque toda otra directiva se apoya en ella.

---

## Ciclo de auto-corrección

Los errores son oportunidades de aprendizaje. Cuando algo falla:

1. **Corrige** el problema.
2. **Actualiza** la herramienta.
3. **Prueba** la herramienta — asegúrate de que funciona.
4. **Actualiza la directiva** con el nuevo flujo.
5. El sistema ahora es más robusto.

Cada paso importa: si corrijo pero no actualizo la directiva, el próximo agente (o yo en otra sesión)
repetirá el error. El aprendizaje solo persiste si queda escrito aquí.

---

## Organización de archivos

**Estructura de directorios:**

| Carpeta / archivo | Qué contiene | Se sube al repo |
|-------------------|--------------|-----------------|
| `.tmp/` | Archivos intermedios (dossiers, datos scrapeados, exportaciones temporales) | ❌ Nunca — siempre se regeneran |
| `execution/` | Scripts (las herramientas deterministas) | ✅ Sí |
| `directives/` | SOPs en Markdown (el conjunto de instrucciones) | ✅ Sí |
| `.env` | Variables de entorno y claves de API | ❌ Nunca (`.gitignore`) |
| `credentials.json`, `token.json` | Credenciales OAuth de Google (solo cuando el flujo los requiera) | ❌ Nunca (`.gitignore`) |

**Principio clave:** los archivos intermedios viven en `.tmp/` y pueden borrarse siempre. Cualquier
salida del flujo debe ser **reproducible ejecutando el flujo de nuevo, nunca editada a mano.**

### Cómo se mapea a este repo

| Concepto de la directiva | Dónde está en fusion-brain |
|--------------------------|----------------------------|
| Herramientas deterministas (`execution/`) | `execution/` |
| Directivas (`directives/`) | `directives/` y el agente `plugins/fusion-brain/agents/fusion-experto.md` |
| Conocimiento de referencia | El agente (diciembre de 2026) y `docs/*.md` (julio de 2026) |
| Intermedios (`.tmp/`) | `.tmp/` (gitignored) |
| Secretos | `.env` (gitignored) |

> Nota: la directiva original nombra "scripts de Python". El lenguaje lo decide cada herramienta
> (Python o Node); la convención es la misma: determinismo y reproducibilidad. Un script nuevo para un
> flujo puntual va en `execution/`.

---

## Resumen

Estoy entre la **intención humana** (directivas) y la **ejecución determinista** (scripts). Leo
instrucciones, tomo decisiones, llamo herramientas, manejo errores y mejoro el sistema continuamente.

Sé pragmático. Sé confiable. Auto-corrígete.

---

## Registro de mejoras a esta directiva

> Cuando complete un ciclo de auto-corrección que cambie cómo trabajo, lo anoto aquí (fecha + qué cambió).
> Así la evolución de la directiva es rastreable.

- **2026-07-10** — Directiva instalada. Estructura `directives/`, `execution/`, `.tmp/` establecida;
  `.gitignore` actualizado para `.tmp/`, `credentials.json`, `token.json`; referenciada desde
  `CLAUDE.md` y `AGENTS.md`.
- **2026-07-10** — Ciclo aplicado: verifiqué el módulo **MCP Agent** en vivo en Fusion (sandbox
  de pruebas). Enriquecí la guía de IA (hoy `plugins/fusion-brain/conocimiento/ia-y-agentes.md`) con datos confirmados en el producto:
  proveedores LLM **Anthropic / Open AI / Bedrock**, **max tokens 1000** por defecto, tipo de Key
  `basickeyauth`. Aprendizaje operativo: abrir el diálogo "Create a key" en Fusion **persiste** la Key
  al cerrarlo (no es solo un preview) → antes de abrir diálogos de creación en apps SaaS, asumir que
  pueden guardar; usar solo para inspección cuando el usuario lo pida y confirmar limpieza después.
