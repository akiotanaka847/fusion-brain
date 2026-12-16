# directives/ — SOPs del agente

Esta carpeta contiene las **directivas**: los procedimientos operativos (SOPs) en Markdown que el agente
lee, sigue y **mejora con el tiempo**. Son la capa de "intención humana" del sistema; la capa de
ejecución determinista vive en [`../execution/`](../execution/).

## Directivas

| # | Archivo | De qué trata |
|---|---------|--------------|
| 00 | [00-instrucciones-agente.md](00-instrucciones-agente.md) | Directiva fundacional: ciclo de auto-corrección + organización de archivos. Todas las demás se apoyan en ella |

## Cómo agregar una directiva

1. Crea `directives/NN-nombre-descriptivo.md` (numera para ordenar).
2. Escribe el SOP: cuándo aplica, pasos, qué herramienta usa, cómo se verifica.
3. Agrégala a la tabla de arriba.
4. Si cambia cómo trabaja el agente, referénciala desde `CLAUDE.md` y `AGENTS.md`.

## Regla de oro

Una directiva no se descarta cuando algo cambia: **se corrige y se versiona.** Ver el ciclo de
auto-corrección en [00-instrucciones-agente.md](00-instrucciones-agente.md).
