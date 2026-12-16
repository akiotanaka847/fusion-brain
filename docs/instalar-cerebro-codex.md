# Usar Fusion Brain con Codex y otros agentes

El plugin es para Claude Code. Codex, Cursor, Gemini CLI y los demás usan el mismo cerebro a través de [`AGENTS.md`](../AGENTS.md), que leen solos al abrir el repositorio.

## Trabajar desde el repositorio

```bash
git clone https://github.com/akiotanaka847/fusion-brain.git
```

Abre esa carpeta con tu agente y pide lo que necesites. Se actualiza con `git pull`.

## Usarlo desde otro proyecto

Agrega esta línea al `AGENTS.md` de tu proyecto, con la ruta donde lo clonaste:

```
Para cualquier tema de Workfront Fusion, lee primero RUTA/fusion-brain/AGENTS.md y síguelo.
```

Es mejor que copiar el archivo: una copia se queda vieja.

## Comprobar que quedó bien

Pregúntale: *¿cómo se llama el módulo iterador de Fusion en un blueprint?* Tiene que contestar `builtin:BasicFeeder`. Si dice `builtin:BasicIterator`, no leyó el cerebro.
