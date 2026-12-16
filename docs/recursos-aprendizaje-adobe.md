# Recursos oficiales y ruta de aprendizaje (Adobe Workfront + Fusion)

> **Qué es este documento:** un índice curado de **recursos oficiales de Adobe** y una **ruta de estudio**
> ordenada, para que quien instale este cerebro pase de cero a productivo con Workfront y Fusion — con
> material oficial, no de terceros.

---

## Mapa de los recursos oficiales

Todo el material oficial de Adobe vive en **Experience League**. Hay dos grandes bloques:

| Bloque | Qué es | Dónde |
|--------|--------|-------|
| **Documentación (docs)** | Referencia exhaustiva de cada función | Experience League → Docs |
| **Tutoriales (Workfront Learn)** | Videos y ejercicios paso a paso, guiados | Experience League → Tutorials |

Y por encima, la **certificación** valida el aprendizaje.

---

## Ruta de aprendizaje sugerida (de cero a Fusion + IA)

### Nivel 1 — Fundamentos de Workfront (el producto base)
1. **Objetos y navegación** — entiende la jerarquía Portfolio → Program → Project → Task → Issue.
   → Resumido en [estructura-workfront.md](estructura-workfront.md).
2. **Gestión del trabajo** — proyectos, tareas, asignaciones, plantillas.
3. **Intake** — requests y request queues (cómo entra el trabajo).
4. **Reportes y dashboards** — y la regla "reportas el objeto y sus padres, no sus hijos".
5. **Administración** — access levels vs permisos, layout templates, custom forms.

### Nivel 2 — Fundamentos de Fusion (el motor)
6. **Anatomía de un escenario** — trigger, módulos, bundles, operaciones.
   → Resumido en [estructura-workfront-fusion.md](estructura-workfront-fusion.md).
7. **Módulos y herramientas** — action/search, router, filter, iterator, aggregator.
8. **Conexiones y webhooks** — cuentas de servicio, triggers instantáneos.
9. **JSON y mapeo** — trabajar con estructuras de datos entre módulos.
10. **Manejo de errores** — directivas y error handling por ruta.
11. **Optimización** — operaciones, performance guardrails.
    → En [plataforma.md](../plugins/fusion-brain/conocimiento/plataforma.md).

### Nivel 3 — Fusion + IA + MCP (lo avanzado, 2026)
12. **Conectores de IA** — MCP Agent module, OpenAI, Gemini File API.
    → [ia-y-agentes.md](../plugins/fusion-brain/conocimiento/ia-y-agentes.md).
13. **Ecosistema MCP de Adobe** — Workfront MCP server, AI Collaborators.
    → [herramientas-mcp.md](../plugins/fusion-brain/conocimiento/herramientas-mcp.md).
14. **Instalar este cerebro en tu agente** — [instalar-cerebro-codex.md](instalar-cerebro-codex.md).

---

## Certificación oficial

- **Adobe Workfront Fusion Developer Professional** — examen **AD0-E902**. Valida que sabes diseñar,
  desarrollar y depurar flujos en Fusion, integrando APIs y automatizando procesos.
- La agenda del examen y su *blueprint* (temario con pesos por sección) salen de la documentación oficial
  de Experience League. Prepárate con la doc + práctica hands-on en un entorno real o test drive.
- El programa migró al **Adobe Certification Portal** (agenda de examen, recursos de estudio, practice
  tests, y validación/compartir badge).

---

## Enlaces oficiales

**Puntos de entrada**
- Experience League — Workfront: https://experienceleague.adobe.com/en/docs/workfront
- Experience League — Workfront Fusion: https://experienceleague.adobe.com/en/docs/workfront-fusion
- Workfront Learn (tutoriales): https://experienceleague.adobe.com/en/docs/workfront-learn/tutorials-workfront/overview

**Fundamentos de Workfront**
- Objetos de Workfront: https://experienceleague.adobe.com/en/docs/workfront/using/basics/navigate/understand-objects
- Gestión del trabajo: https://experienceleague.adobe.com/en/docs/workfront/using/manage-work/manage-work
- Request queues (best practice): https://experienceleague.adobe.com/en/docs/workfront-learn/tutorials-workfront/best-practices/request-queues-bp
- Aprobaciones: https://experienceleague.adobe.com/en/docs/workfront/using/review-and-approve-work/work-approvals/approval-process-in-workfront
- Access levels: https://experienceleague.adobe.com/en/docs/workfront/using/administration-and-setup/add-users/access-levels/access-level-overview

**Fundamentos de Fusion**
- Glosario de Fusion: https://experienceleague.adobe.com/en/docs/workfront-fusion/using/get-started-with-fusion/understand-workfront-fusion/fusion-glossary
- Scenario overview: https://experienceleague.adobe.com/en/docs/workfront-fusion/using/get-started-with-fusion/understand-workfront-fusion/scenario-overview
- Navegar Fusion: https://experienceleague.adobe.com/en/docs/workfront-fusion/using/get-started-with-fusion/navigate-workfront-fusion/navigate-workfront-fusion
- Best practices de Fusion (webinar): https://experienceleague.adobe.com/en/docs/events/adobe-customer-success-webinar-recordings/2025/workfront2025/adobe-workfront-fusion-best-practices
- Performance guardrails: https://experienceleague.adobe.com/en/docs/workfront-fusion/using/references/scenarios/fusion-performance-guardrails

**IA y MCP**
- AI Prompt en un escenario: https://experienceleague.adobe.com/en/docs/workfront-fusion/using/create-scenarios/add-modules/add-an-ai-prompt-to-your-scenario
- Workfront MCP server: https://experienceleague.adobe.com/en/docs/workfront/using/basics/workfront-mcp-server/workfront-mcp-server-overview

**Certificación**
- Overview de certificación Workfront: https://experienceleague.adobe.com/en/docs/certification/program/technical-certifications/aw/aw-overview
- Fusion Developer Professional (AD0-E902): https://experienceleague.adobe.com/en/docs/certification/program/technical-certifications/aw/aw-professional/aw-fusion-p-developer

---

## Cómo usar este cerebro para aprender

Los `.md` de este repo están escritos para **acelerar** esa ruta: resumen lo esencial, lo conectan entre
sí y lo aterrizan a casos reales de automatización. Úsalos como el "índice inteligente" y salta a la
documentación oficial cuando necesites el detalle exhaustivo.
