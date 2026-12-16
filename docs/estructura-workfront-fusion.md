# Estructura de Adobe Workfront Fusion (el motor de automatización)

> **Qué es este documento:** la anatomía completa de **Workfront Fusion** — la plataforma de
> integración/automatización (iPaaS) de Adobe. Explica cada pieza (escenarios, módulos, conexiones,
> webhooks, data stores, funciones…), cómo fluye la data, y cómo se organiza la interfaz.
>
> Complementos: [estructura-workfront.md](estructura-workfront.md) (el producto base sobre el que
> automatiza) y [ia-y-agentes.md](../plugins/fusion-brain/conocimiento/ia-y-agentes.md) (cómo meter IA en un escenario).

---

## La idea en una frase

Si Workfront es el **sistema de registro**, Fusion es el **sistema de automatización**: conecta Workfront
con otras apps (SharePoint, Excel, Google, LLMs, cualquier API) y mueve/transforma datos entre ellas sin
que un humano lo haga a mano.

---

## 1. El escenario y cómo fluye la data

- **Scenario (escenario):** una serie de pasos automatizados creada por el usuario. **Siempre empieza con
  un trigger** y encadena módulos.
- **Bundle:** la unidad básica de datos que un módulo recibe o devuelve (piensa "un registro"). La data
  viaja de módulo en módulo como bundles.
- **Operation (operación):** una tarea que ejecuta un módulo (leer un registro, subir un archivo). **Es la
  unidad con la que Fusion cobra el consumo.**
- **Cycle (ciclo):** las dos fases de una corrida — *operation* y *commit* — que pueden repetirse.

```
[Trigger] → [Módulo] → [Router] ─→ [Filter] → [Módulo]
                               └─→ [Iterator] → [Módulo] → [Aggregator] → [Módulo]
```

---

## 2. Tipos de módulo (el vocabulario esencial)

Un **módulo** es un paso del escenario que hace una función dentro de una app.

| Tipo | Qué hace |
|------|----------|
| **Trigger** | Inicia el escenario. Dos sabores: **polling** (revisa cada X tiempo — "watch") e **instant/webhook** (dispara al instante ante un cambio) |
| **Action** | Lee o escribe datos en una app (crear, actualizar, borrar, obtener) |
| **Search** | Busca varios registros que cumplan un criterio |
| **Router** | Duplica la data o abre **rutas** paralelas para tratar grupos distintos |
| **Filter** | Se pone *entre* módulos; solo deja pasar bundles que cumplen un criterio |
| **Iterator** | Toma **un** bundle con una colección y lo parte en **varios** bundles (uno por elemento) |
| **Aggregator** | Lo inverso: junta **varios** bundles en **uno** solo |

> 💡 Iterator + Aggregator son la pareja para procesar listas: separas, transformas cada elemento, y
> vuelves a juntar.

---

## 3. La interfaz de Fusion (menú lateral)

Cada área del menú corresponde a un tipo de recurso reutilizable:

| Área | Qué guarda |
|------|-----------|
| **Scenarios** | Tus automatizaciones |
| **Templates** | Plantillas de escenario (para arrancar rápido) |
| **Connections** | Credenciales/permisos para conectar apps |
| **Webhooks** | Los endpoints instantáneos que disparan escenarios |
| **Keys** | Claves reutilizables (ej. la LLM key del MCP Agent, tipo `basickeyauth`) |
| **Data stores** | Mini bases de datos internas de Fusion |
| **Data structures** | Definiciones de la forma de la data (esquemas) |
| **Functions** | Funciones JavaScript personalizadas |
| **Packages** (Beta) | Empaquetado/portabilidad de escenarios |
| **Team / Org overview** | Vista del equipo y de la organización |

---

## 4. Las piezas reutilizables en detalle

### Connections (conexiones)
Contienen las **credenciales y permisos** para que Fusion interactúe con una app. Creas una conexión una
vez y la reutilizas en muchos módulos. **Buena práctica: usar cuentas de servicio, no personales.**

### Webhooks
Un **trigger instantáneo**: la app externa "avisa" a Fusion de un cambio y el escenario corre de inmediato
(ej. "cuando se envía un issue a este proyecto de Workfront"). Se agrega con el módulo *Webhooks → Custom
Webhook*. El **token del webhook viaja en la URL** — trátalo como secreto.

### Data stores
Pequeñas bases de datos que viven **fuera** de los escenarios. Sirven para pasar datos entre escenarios o
entre corridas distintas del mismo escenario (ej. cachear resultados, llevar un estado).

### Data structures
El **esquema** (forma) de la data: qué campos tiene un bundle y de qué tipo. Ayudan a validar y mapear.

### Functions
Funciones **JavaScript** personalizadas para transformar datos. Requieren licencia de **Adobe App
Builder**. (Además, Fusion trae muchas funciones integradas de texto, fecha, matemáticas, etc. sin
necesidad de App Builder.)

### Keys
Claves reutilizables. Ejemplo relevante: la **LLM key** del MCP Agent module (proveedores
Anthropic/OpenAI/Bedrock) — ver [ia-y-agentes.md](../plugins/fusion-brain/conocimiento/ia-y-agentes.md).

---

## 5. Conectores y apps

- **Connector:** el conjunto de módulos de una app (ej. el conector de Workfront, el de OpenAI, el de
  Google Sheets).
- Si una app no tiene conector nativo pero expone **API REST**, se usa el módulo **HTTP** genérico.
- El **conector de Workfront** es el que permite a Fusion crear/leer/actualizar los objetos del producto
  base (proyectos, tareas, issues, custom forms…). Ver [estructura-workfront.md](estructura-workfront.md).

---

## 6. Operaciones, consumo y límites

- Fusion **cobra por operación**, no por escenario. Diseñar para minimizar operaciones = ahorrar dinero.
- Palancas: filtrar justo después del trigger, preferir *watch/instant* sobre schedules, usar llamadas
  batch, no llamar IA sobre registros que no califican.
- Los **límites duros** (timeout 40 min, >150 módulos degrada, blueprint <3 MB, memoria 1 GB, webhook
  payload 5 MB, 100 req/s, etc.) están en la tabla de *performance guardrails* de
  [plataforma.md](../plugins/fusion-brain/conocimiento/plataforma.md).

---

## 7. Manejo de errores (resumen)

- **A nivel de ruta**, no por módulo (defines la lógica una vez por rama).
- Directivas: **Resume** (sustituye la salida y marca éxito), **Ignore** (ignora y marca éxito) — úsalas
  con cuidado.
- Categorías: **2xx** éxito · **4xx** endpoint/formato · **5xx** servidor (revisa credenciales primero).

---

## Glosario rápido

| Término | Definición |
|---------|-----------|
| Scenario | Serie de pasos automatizados; empieza con un trigger |
| Module | Un paso del escenario |
| Bundle | Unidad básica de datos (un "registro") |
| Operation | Tarea de un módulo; unidad de cobro |
| Cycle | Fases operation + commit de una corrida |
| Connection | Credenciales para conectar una app |
| Connector | El set de módulos de una app |
| Trigger | Módulo que inicia el escenario (polling o instant/webhook) |
| Router / Filter | Abrir rutas / dejar pasar solo lo que cumple criterio |
| Iterator / Aggregator | Partir un bundle en varios / juntar varios en uno |
| Data store | Mini BD fuera de los escenarios |
| Function | Función JS personalizada (requiere App Builder) |

---

## Fuentes

- [Fusion glossary](https://experienceleague.adobe.com/en/docs/workfront-fusion/using/get-started-with-fusion/understand-workfront-fusion/fusion-glossary)
- [Scenario overview](https://experienceleague.adobe.com/en/docs/workfront-fusion/using/get-started-with-fusion/understand-workfront-fusion/scenario-overview)
- [Navigate Workfront Fusion](https://experienceleague.adobe.com/en/docs/workfront-fusion/using/get-started-with-fusion/navigate-workfront-fusion/navigate-workfront-fusion)
- [Webhooks](https://experienceleague.adobe.com/en/docs/workfront-fusion/using/references/apps-and-their-modules/universal-connectors/webhooks-updated)
- [Adobe Workfront modules (conector de Workfront)](https://experienceleague.adobe.com/en/docs/workfront-fusion/using/references/apps-and-their-modules/adobe-connectors/workfront-modules)
- [Fusion performance guardrails](https://experienceleague.adobe.com/en/docs/workfront-fusion/using/references/scenarios/fusion-performance-guardrails)
