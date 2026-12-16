# execution: herramientas deterministas

Esta carpeta contiene las **herramientas deterministas**: scripts que, con la misma entrada, siempre
producen la misma salida. Son la capa de "ejecución confiable" del sistema; la capa de decisión
(directivas) vive en [`../directives/`](../directives/).

## Principio

- **Determinismo:** sin aleatoriedad no controlada; misma entrada → misma salida.
- **Reproducibilidad:** cualquier salida debe poder regenerarse corriendo el script, nunca editándola a mano.
- **Intermedios a `.tmp/`:** los archivos temporales que produzca un script van a `.tmp/` (gitignored).

## Herramientas de este repo

| Herramienta | Ubicación | Qué hace |
|-------------|-----------|----------|
| Prueba del agente | [`eval-agente/`](eval-agente/) | Blueprint con doce problemas plantados y lo que el agente tiene que encontrar |

Scripts nuevos y puntuales (Python o Node) para un flujo específico van **aquí**, en `execution/`.
