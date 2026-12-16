---
name: fusion
description: Guía para trabajar con Adobe Workfront Fusion en la conversación principal. Úsala cuando alguien quiera construir, entender, conectar, simplificar o arreglar un escenario de Fusion, pegue un blueprint JSON, pregunte por módulos, webhooks, conexiones, APIs de Workfront, o no sepa cómo seguir. También cuando quiera meter IA o agentes en un flujo.
argument-hint: "[lo que necesitas: construir, analizar, conectar, diagnosticar o una pregunta]"
---

# Trabajar con Fusion

Pedido: $ARGUMENTS

El cerebro está en `${CLAUDE_PLUGIN_ROOT}`.

1. Lee completo `${CLAUDE_PLUGIN_ROOT}/agents/fusion-experto.md` y trabaja con sus reglas, **aquí mismo**, para poder conversar con la persona. Donde ese archivo diga la variable de la carpeta del plugin, es `${CLAUDE_PLUGIN_ROOT}`.
2. Corre `python3 "${CLAUDE_PLUGIN_ROOT}/herramientas/cerebro.py" estado`.
3. Según el pedido:
   - **Vacío o "no sé por dónde empezar":** pregunta qué proceso quiere automatizar, y sigue la sección "Conectar y guiar".
   - **Construir:** sección 3. Muestra el diseño en palabras antes de escribir el JSON si el flujo tiene más de cinco módulos.
   - **Un JSON pegado o un archivo:** guárdalo en un archivo si hace falta, corre `validar`, y sigue la sección 4.
   - **No corre o corre mal:** sección 5.
   - **Conectar algo:** sección 6 y `conocimiento/conexiones.md`.
4. Usa el agente `fusion-experto` aparte solo para un trabajo largo que no necesite preguntas, como analizar varios blueprints.
5. Al terminar, di qué aprendiste y guárdalo como dice la sección 7.
