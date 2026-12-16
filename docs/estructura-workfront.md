# Estructura de Adobe Workfront (el producto base)

> **Qué es este documento:** el mapa completo de **Workfront "solo"** — la plataforma de *gestión del
> trabajo* (no la de automatización, que es Fusion). Explica cómo se organiza el trabajo, qué objetos
> existen, cómo se relacionan y las piezas clave (intake, custom forms, aprobaciones, proofing, reportes,
> permisos). Es la base para entender *sobre qué* automatiza Fusion.
>
> Complemento: [estructura-workfront-fusion.md](estructura-workfront-fusion.md) (el motor de automatización).

---

## La idea en una frase

Workfront es el **sistema de registro** del trabajo de marketing/operaciones: dónde viven los proyectos,
tareas, aprobaciones, presupuestos y documentos. Todo lo que ves es un **objeto** guardado en su base de
datos, y esos objetos se relacionan en una jerarquía estricta.

---

## 1. La jerarquía del trabajo (lo más importante)

De lo más amplio a lo más pequeño:

```
Portfolio  →  Program  →  Project  →  Task  →  (Subtask)
                                   ↘  Issue
```

| Objeto | Qué es | Regla clave |
|--------|--------|-------------|
| **Portfolio** | Colección de proyectos que compiten por los mismos recursos, presupuesto o tiempo | El contenedor más alto |
| **Program** | Subgrupo dentro de un portafolio | **Siempre** vive dentro de un Portfolio; nunca solo |
| **Project** | El trabajo planeado grande. Se divide en tareas | Puede vivir en un Program/Portfolio o suelto |
| **Task** | Unidad de trabajo **planeada** dentro de un proyecto. Puede tener subtareas | **Nunca** existe fuera de un proyecto |
| **Issue** | Trabajo **no planeado** / que surge inesperado (bug, petición, excepción) | Vive en un Project o Task; nunca solo |
| **Request** | Una solicitud que, al enviarse, **genera un Issue** | Es la puerta de entrada del trabajo (intake) |

### Relaciones padre-hijo (para entender reportes y automatizaciones)

| Objeto | Padres | Hijos |
|--------|--------|-------|
| Portfolio | — | Programs, Projects |
| Program | Portfolio | Projects |
| Project | Portfolio, Program | Tasks, Issues, Documents, Notes, Hours, Users |
| Task | Project | Subtasks, Issues, Documents, Notes, Hours, Users |
| Issue | Project, Task | Documents, Notes, Hours, Users |

> ⚠️ **Regla de reportes que sorprende a todos:** puedes reportar sobre el objeto que eliges **y sus
> padres**, pero **no sobre sus hijos**. Un reporte de Tareas puede mostrar datos del Proyecto padre;
> un reporte de Proyectos **no** puede desglosar sus Tareas. Esto también guía cómo diseñas
> automatizaciones en Fusion (de qué objeto "cuelgas" el trigger).

---

## 2. Intake: cómo entra el trabajo (Requests + Request Queues)

Es donde más se automatiza con Fusion, así que conviene entenderlo bien.

- **Request Queue** = un **proyecto** de Workfront designado como buzón de entrada. Un admin lo publica
  como "Help Request Queue".
- Piezas que lo componen:
  | Pieza | Para qué |
  |-------|----------|
  | **Queue Topics** | Los "temas" que el solicitante elige (tipo de solicitud) |
  | **Routing Rules** | A quién/dónde se enruta cada tema |
  | **Topic Groups** | Agrupan temas (opcional) |
  | **Custom Forms** | Capturan datos estructurados de la solicitud |
  | **Approval Processes** | Aprobación automática al enviar (solo procesos de tipo *Issue*) |
  | **Default Durations** | Duración por defecto del trabajo |

Cada request enviado se convierte en un **Issue** dentro de la cola, listo para triage y conversión a
tarea/proyecto.

---

## 3. Custom Forms y campos personalizados

- **Custom Forms** = formularios que adjuntas a cualquier objeto (proyecto, tarea, issue, request…) para
  capturar datos que Workfront no trae de fábrica.
- Buenas prácticas: usa formularios "universales" para capturar datos consistentes a nivel empresa.
- Son el puente entre lo que el negocio necesita y lo que Fusion luego lee/escribe por API.

---

## 4. Aprobaciones y revisión de contenido

- **Approval Processes** — flujos de autorización. Hay procesos para **Project**, **Task**, **Issue** y
  **Document**. Se pueden encadenar a colas de request.
- **Proof / Proofing (Workfront Proof)** — revisión visual de documentos/creativos: comentarios sobre la
  pieza, marcas, decisiones (aprobado / cambios / rechazado), versiones y flujos de revisores.

---

## 5. Objetos organizacionales y de acceso

| Objeto | Qué es |
|--------|--------|
| **User** | Persona con cuenta en el sistema |
| **Team** | Conjunto de usuarios para asignación y colaboración |
| **Group** | División organizacional (para control de acceso y administración) |
| **Company** | Entidad de negocio (interna o externa, ej. un cliente o proveedor) |
| **Job Role** | Rol/puesto para planeación de recursos y asignación |

### Access Levels ≠ Permissions (distinción crítica)

- **Access Level** = qué puedes hacer con *tipos* de objeto en general (¿puedes crear proyectos?, ¿editar
  tareas?). Se asigna a cada usuario.
- **Permissions** = qué puedes ver/hacer sobre un objeto *específico* creado por otra persona.
- **Layout Templates** = controlan qué ve cada perfil en la interfaz (menús, pestañas, campos) — no son
  permisos, son presentación.

---

## 6. Reportes y tableros

| Objeto | Qué es |
|--------|--------|
| **Report** | Consulta de datos sobre un tipo de objeto (con View / Filter / Grouping) |
| **Dashboard** | Colección de reportes; también sirve para *trabajar* (encontrar, actualizar, completar trabajo), no solo mirar |
| **View / Filter / Grouping** | Componentes que personalizan un reporte (columnas, criterios, agrupación) |

---

## 7. Otros objetos útiles

- **Document** — archivos adjuntos a proyectos, tareas, issues o portafolios.
- **Template** — proyecto reutilizable (blueprint) para arrancar trabajo repetible.
- **Workfront Planning** — módulo más nuevo para planeación/ideación ligera, con "records" y vistas
  flexibles, antes de aterrizar en proyectos formales.

---

## Cómo se conecta con Fusion

Fusion lee y escribe **todos** estos objetos vía la API/conector de Workfront: crea proyectos desde una
plantilla, convierte issues en tareas, llena custom forms, lanza aprobaciones, mueve documentos, etc.
Entender esta estructura es lo que te permite diseñar automatizaciones que "hablan el idioma" de Workfront.
→ Ver [estructura-workfront-fusion.md](estructura-workfront-fusion.md) y
[ia-y-agentes.md](../plugins/fusion-brain/conocimiento/ia-y-agentes.md).

---

## Fuentes

- [Adobe Workfront objects overview](https://experienceleague.adobe.com/en/docs/workfront/using/basics/navigate/understand-objects)
- [Manage work](https://experienceleague.adobe.com/en/docs/workfront/using/manage-work/manage-work)
- [Portfolio overview](https://experienceleague.adobe.com/en/docs/workfront/using/manage-work/portfolio-management/portfolio-overview-in-adobe-workfront/portfolio-overview)
- [Programs overview](https://experienceleague.adobe.com/en/docs/workfront/using/manage-work/portfolio-management/create-and-manage-programs/programs-overview)
- [Create a Request Queue](https://experienceleague.adobe.com/en/docs/workfront/using/manage-work/requests/create-and-manage-request-queues/create-request-queue)
- [Request queues best practice](https://experienceleague.adobe.com/en/docs/workfront-learn/tutorials-workfront/best-practices/request-queues-bp)
- [Approval process overview](https://experienceleague.adobe.com/en/docs/workfront/using/review-and-approve-work/work-approvals/approval-process-in-workfront)
- [Access Levels overview](https://experienceleague.adobe.com/en/docs/workfront/using/administration-and-setup/add-users/access-levels/access-level-overview)
- [Adobe Workfront Planning overview](https://experienceleague.adobe.com/en/docs/workfront/using/adobe-workfront-planning/adobe-workfront-planning-general-information/planning-overview)
