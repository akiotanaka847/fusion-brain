#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Herramientas del cerebro de Workfront Fusion. Solo biblioteca estándar (Python 3.9 o superior).

  estado                              qué sabe el cerebro y qué tan al día está
  modulos buscar TEXTO                busca módulos por nombre, app o para qué sirven
  modulos ver APP:MODULO              campos reales del módulo (parameters y mapper)
  modulos apps [TEXTO]                apps del catálogo de Fusion
  validar ARCHIVO [--items N --eventos N] [--json]
                                      revisa un blueprint: estructura, módulos, referencias,
                                      riesgos, cuellos de botella y operaciones
  docs sincronizar                    baja o actualiza la documentación de Adobe (Markdown)
  docs buscar TEXTO [--repo fusion|workfront] [--max N]
  docs novedades [--ver RUTA]         qué cambió Adobe entre las dos últimas sincronizaciones
  aprender nota --tema T --texto ... --fuente adobe|medido|equipo --evidencia ...
  aprender blueprint ARCHIVO          aprende módulos de un export real (estructura, sin valores)
  aprender app ARCHIVO                aprende una app desde la respuesta de fusion_apps_get
  aprender listar [TEXTO] | confirmar ID --evidencia ... | retirar ID --motivo ...
  aprender compartir --repo RUTA [--app NOMBRE]
                                      copia lo aprendido al repositorio, para un pull request
  privado RUTA                        busca datos privados en un archivo o una carpeta

En ~/.fusion-brain/privado.txt va, uno por línea, lo que nunca debe salir de esta máquina:
nombres de clientes, de personas, de proyectos. Esa lista no se copia al repositorio.

Lo aprendido vive en ~/.fusion-brain (o en FUSION_BRAIN_DATOS) y sobrevive a las
actualizaciones del plugin. Nada se sube a ningún lado desde aquí.
"""
import argparse
import datetime
import difflib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import unicodedata

RAIZ = pathlib.Path(__file__).resolve().parent.parent
CATALOGO = RAIZ / "catalogo"
CONOCIMIENTO = RAIZ / "conocimiento"
REPOS = {
    "fusion": ("https://github.com/AdobeDocs/workfront-fusion.en.git", "/help/**/*.md"),
    "workfront": ("https://github.com/AdobeDocs/workfront.en.git", "/help/**/*.md"),
}
TEMAS = ("plataforma", "modulos", "mapeo", "conexiones", "workfront", "ia", "webhooks",
         "errores", "rendimiento", "cadenas", "herramientas", "otro")


def datos():
    ruta = pathlib.Path(os.environ.get("FUSION_BRAIN_DATOS") or pathlib.Path.home() / ".fusion-brain")
    ruta.mkdir(parents=True, exist_ok=True)
    return ruta


def hoy():
    return datetime.date.today().isoformat()


def leer_json(ruta, defecto):
    try:
        return json.loads(pathlib.Path(ruta).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return defecto


def escribir_json(ruta, valor):
    ruta = pathlib.Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_suffix(ruta.suffix + ".tmp")
    tmp.write_text(json.dumps(valor, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(ruta)


def plano(texto):
    t = unicodedata.normalize("NFD", str(texto).lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


# ───────────────────────────── catálogo ─────────────────────────────

def catalogo():
    """Catálogo del repositorio más lo aprendido en esta máquina."""
    base = leer_json(CATALOGO / "modulos.json", {"apps": {}, "modulos": {}, "no_existen": {}})
    local = leer_json(datos() / "catalogo-local.json", {"apps": {}, "modulos": {}})
    for app, v in local.get("apps", {}).items():
        base["apps"][app] = {**base["apps"].get(app, {}), **v}
    for mid, v in local.get("modulos", {}).items():
        base["modulos"][mid] = unir_modulo(base["modulos"].get(mid), v)
    return base


def unir_modulo(a, b):
    if not a:
        return b
    r = dict(a)
    r["versiones"] = sorted(set(a.get("versiones", [])) | set(b.get("versiones", [])))
    r["visto"] = bool(a.get("visto") or b.get("visto"))
    for lado in ("parameters", "mapper"):
        campos = {c["nombre"]: c for c in a.get(lado, [])}
        for c in b.get(lado, []):
            if c["nombre"] not in campos or len(c) > len(campos[c["nombre"]]):
                campos[c["nombre"]] = c
        r[lado] = sorted(campos.values(), key=lambda c: c["nombre"]) if not a.get("definicion") else list(campos.values())
    if b.get("definicion") and not a.get("definicion"):
        r.update({k: v for k, v in b.items() if k not in ("versiones", "visto", "parameters", "mapper")})
    return r


def campos_de(lista, cuando="", salida=None):
    """Aplana los campos de una definición, incluidos los que dependen de otro."""
    salida = {} if salida is None else salida
    for f in lista or []:
        if not isinstance(f, dict) or not f.get("name"):
            continue
        opciones = f.get("options")
        tienda = opciones.get("store") if isinstance(opciones, dict) else opciones
        c = {"nombre": f["name"], "tipo": str(f.get("type", "")).split(":")[0]}
        if f.get("required") and not cuando:
            c["obligatorio"] = True
        if f.get("label") and not str(f["label"]).startswith("<"):
            c["etiqueta"] = re.sub(r"<[^>]+>", "", str(f["label"]))[:80]
        if f.get("default") not in (None, "", [], {}):
            c["defecto"] = f["default"]
        if cuando:
            c["cuando"] = cuando
        if isinstance(tienda, list):
            valores = [x.get("value") for x in tienda if isinstance(x, dict) and "value" in x]
            if valores:
                c["valores"] = valores[:25]
        if isinstance(f.get("spec"), list):
            c["elementos"] = [x["name"] for x in f["spec"] if isinstance(x, dict) and x.get("name")]
        salida.setdefault(f["name"], c)
        if isinstance(opciones, dict) and isinstance(opciones.get("nested"), list):
            campos_de(opciones["nested"], cuando or "según " + f["name"], salida)
        for x in tienda if isinstance(tienda, list) else []:
            if isinstance(x, dict) and isinstance(x.get("nested"), list):
                campos_de(x["nested"], "%s = %s" % (f["name"], x.get("value")), salida)
    return list(salida.values())


TIPOS = {"triggers": "disparador", "actions": "accion", "searches": "busqueda", "aggregators": "agregador",
         "feeders": "iterador", "transformers": "transformador", "routers": "router", "directives": "directiva"}


def aprender_app(respuesta):
    """Convierte la respuesta de fusion_apps_get en entradas de catálogo."""
    a = respuesta.get("data", respuesta)
    if "name" not in a or not any(isinstance(a.get(s), list) for s in TIPOS):
        raise SystemExit("ERROR: no parece una respuesta de fusion_apps_get (falta name o los módulos)")
    mayor = int(str(a.get("version", "1")).split(".")[0] or 1)
    apps = {a["name"]: {"etiqueta": a.get("label", a["name"]), "version": mayor, "definicion": True}}
    mods = {}
    for seccion, tipo in TIPOS.items():
        for m in a.get(seccion) or []:
            if not isinstance(m, dict) or not m.get("name"):
                continue
            e = {"tipo": tipo, "etiqueta": m.get("label") or m["name"], "versiones": [mayor], "definicion": True,
                 "parameters": campos_de(m.get("parameters")), "mapper": campos_de(m.get("expect"))}
            if m.get("description"):
                e["descripcion"] = re.sub(r"<[^>]+>", "", str(m["description"]))[:160]
            if m.get("deprecated"):
                e["obsoleto"] = True
            if m.get("listener") or m.get("type") == "webhook":
                e["instantaneo"] = True
            mods["%s:%s" % (a["name"], m["name"])] = e
    return {"apps": apps, "modulos": mods}


CLAVE_SEGURA = re.compile(r"^[A-Za-z_$][A-Za-z0-9_$.]{0,60}$")


def aprender_blueprint(bp):
    """Aprende módulos de un blueprint real. Guarda nombres de campos, nunca valores."""
    apps, mods = {}, {}
    for m, _ in recorrer(bp.get("flow", [])):
        mid = m.get("module", "")
        if ":" not in mid:
            continue
        app = mid.split(":")[0]
        apps.setdefault(app, {})
        # En las cadenas los campos del mapper los define quien armó la data structure: no se guardan.
        mapper = [] if app == "chain" else sorted(k for k in (m.get("mapper") or {}) if CLAVE_SEGURA.match(k))
        params = sorted(k for k in (m.get("parameters") or {}) if CLAVE_SEGURA.match(k))
        nuevo = {"versiones": [int(m.get("version") or 1)], "visto": True,
                 "parameters": [{"nombre": k} for k in params], "mapper": [{"nombre": k} for k in mapper]}
        mods[mid] = unir_modulo(mods.get(mid), nuevo)
    return {"apps": apps, "modulos": mods}


def sumar_al_catalogo(destino, nuevo):
    cat = leer_json(destino, {"apps": {}, "modulos": {}})
    antes = set(cat.get("modulos", {}))
    for app, v in nuevo["apps"].items():
        cat["apps"][app] = {**cat["apps"].get(app, {}), **v}
    for mid, v in nuevo["modulos"].items():
        cat["modulos"][mid] = unir_modulo(cat["modulos"].get(mid), v)
    escribir_json(destino, cat)
    return sorted(set(nuevo["modulos"]) - antes)


def recorrer(flow, camino=()):
    """Todos los módulos del flujo, con rutas y manejadores de error."""
    for m in flow or []:
        yield m, camino
        for i, r in enumerate(m.get("routes") or []):
            yield from recorrer(r.get("flow") or [], camino + ((m.get("id"), i),))
        yield from recorrer(m.get("onerror") or [], camino + ((m.get("id"), "error"),))


# ───────────────────────────── validador ─────────────────────────────

FUNCIONES = set("""get if ifempty switch omit pick mergeCollections isBlank in ifin case length lower upper capitalize
startcase ascii replace trim substring indexOf toBinary toString encodeURL decodeURL escapeHTML escapeMarkdown stripHTML
contains split md5 sha1 sha256 sha512 base64 concat join keys slice merge remove add map shuffle sort reverse flatten
distinct toCollection toArray arrayDifference arrayElement deDuplicate first last addSeconds addMinutes addHours addDays
addWeekDays addMonths addYears setSecond setMinute setHour setDay setDate setMonth setYear formatDate parseDate dayOfMonth
dayOfWeek daysInMonth daysInSplitWeek daysInYear dateMax dateMin endOfMonth hour isWeekend minute month second startOfMonth
weekDayDiff workMinutesDiff year dateDifference average ceil floor max min round sum parseNumber formatNumber abs div ln log
number power prod sortAscNum sortDescNum sqrt sub median stdevP stdevS trunc""".split())
OPERADORES = {"exist", "notexist"}
OPERADOR = re.compile(r"^(text|number|date|time|boolean|array|semver):[a-z]+(:ci)?$")
DIRECTIVAS = {"builtin:Ignore", "builtin:Break", "builtin:Resume", "builtin:Commit", "builtin:Rollback"}
AJUSTES = {"roundtrips", "maxErrors", "autoCommit", "autoCommitTriggerLast", "sequential", "confidential", "dataloss", "dlq"}
SECRETO = re.compile(
    r"(?i)\b(bearer|basic)\s+[A-Za-z0-9._~+/=-]{16,}"
    r"|\b(sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|xox[abpr]-[A-Za-z0-9-]{10,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{30,})"
    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----"
    r"|eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}")
CABECERA_SECRETA = re.compile(r"(?i)^(authorization|x-api-key|api-key|apikey|x-auth-token|sessionid|client[_-]?secret|password)$")
WEBHOOK = re.compile(r"https?://hook\.[a-z0-9.-]+/[A-Za-z0-9]{12,}")
LECTURA = re.compile(r"(?i)(^|:)(get|list|search|read|download|find)")


def textos(valor, ruta=""):
    if isinstance(valor, dict):
        for k, v in valor.items():
            yield from textos(v, "%s.%s" % (ruta, k) if ruta else str(k))
    elif isinstance(valor, list):
        for i, v in enumerate(valor):
            yield from textos(v, "%s[%d]" % (ruta, i))
    elif isinstance(valor, str):
        yield ruta, valor


def expresiones(texto):
    """Contenido de cada {{...}}; None si las llaves no cierran."""
    partes, i = [], 0
    while True:
        a = texto.find("{{", i)
        if a < 0:
            return partes
        b = texto.find("}}", a)
        if b < 0:
            return None
        partes.append(texto[a + 2:b])
        i = b + 2


def sin_textos(expr):
    return re.sub(r'"(?:\\.|[^"\\])*"', '""', expr)


def referencias(m):
    ids = set()
    for lado in (m.get("mapper"), m.get("parameters"), m.get("filter")):
        for _, t in textos(lado):
            for e in expresiones(t) or []:
                limpio = re.sub(r"`[^`]*`", "`", sin_textos(e))
                ids |= {int(x) for x in re.findall(r"(?<![\w.`)\]])(\d+)\.(?=[`A-Za-z_$\[])", limpio)}
    return ids


def argumentos(expr, nombre):
    """Argumentos de cada llamada a una función dentro de una expresión."""
    for ini in re.finditer(r"\b%s\s*\(" % nombre, expr):
        prof, args, actual, comillas, i = 1, [], "", False, ini.end()
        while i < len(expr) and prof:
            c = expr[i]
            if c == '"' and expr[i - 1] != "\\":
                comillas = not comillas
            if not comillas:
                prof += (c == "(") - (c == ")")
                if c == ";" and prof == 1:
                    args.append(actual.strip())
                    actual, i = "", i + 1
                    continue
            if prof:
                actual += c
            i += 1
        yield args + [actual.strip()]


class Informe:
    def __init__(self):
        self.hallazgos = []

    def poner(self, nivel, regla, texto, modulo=None, arreglo=""):
        h = {"nivel": nivel, "regla": regla, "modulo": modulo, "texto": texto, "arreglo": arreglo}
        if h not in self.hallazgos:
            self.hallazgos.append(h)


def validar(bp, items=None, eventos=None):
    inf, cat = Informe(), catalogo()
    E, A, N = "error", "aviso", "nota"
    if not isinstance(bp, dict) or not isinstance(bp.get("flow"), list) or not bp.get("flow"):
        inf.poner(E, "sin-flujo", "El JSON no tiene una lista 'flow' con módulos: no es un blueprint.")
        return {"hallazgos": inf.hallazgos, "modulos": 0}
    meta = bp.get("metadata") if isinstance(bp.get("metadata"), dict) else {}
    ajustes = meta.get("scenario") if isinstance(meta.get("scenario"), dict) else {}
    todos = list(recorrer(bp["flow"]))
    porid, primero = {}, bp["flow"][0]

    # Estructura general
    tam = len(json.dumps(bp, ensure_ascii=False).encode("utf-8"))
    if tam > 5 * 1024 * 1024:
        inf.poner(E, "tamano", "El blueprint pesa %.1f MB; el máximo es 5 MB." % (tam / 1048576))
    elif tam > 3 * 1024 * 1024:
        inf.poner(A, "tamano", "El blueprint pesa %.1f MB; Adobe recomienda menos de 3 MB." % (tam / 1048576),
                  arreglo="Seleccionar solo los campos necesarios en los módulos con muchos campos.")
    if len(str(bp.get("name", ""))) > 120:
        inf.poner(E, "nombre-largo", "El nombre pasa de 120 caracteres.")
    if not bp.get("name"):
        inf.poner(A, "sin-nombre", "El blueprint no tiene nombre.")
    if len(todos) > 150:
        inf.poner(A, "muchos-modulos", "%d módulos: con más de 150 el rendimiento cae." % len(todos),
                  arreglo="Partir el escenario por responsabilidad.")
    if not meta:
        inf.poner(E, "sin-metadata", "Falta 'metadata' con 'scenario' y 'designer'.")
    for k in sorted(set(ajustes) - AJUSTES):
        inf.poner(A, "ajuste-desconocido", "metadata.scenario.%s no es un ajuste conocido." % k)
    if meta and not ajustes:
        inf.poner(A, "sin-ajustes", "Falta metadata.scenario: el escenario tomará los valores por defecto.")

    # Módulo por módulo
    for m, camino in todos:
        mid, i = m.get("module", ""), m.get("id")
        if not isinstance(i, int):
            inf.poner(E, "id-invalido", "Módulo %r sin un id numérico." % mid, i)
        elif i in porid:
            inf.poner(E, "id-repetido", "El id %d se usa en dos módulos." % i, i)
        porid[i] = m
        if not re.match(r"^[a-z0-9-]+:[A-Za-z0-9_]+$", str(mid)):
            inf.poner(E, "modulo-invalido", "'%s' no tiene la forma app:Modulo." % mid, i)
            continue
        app = mid.split(":")[0]
        if mid in cat.get("no_existen", {}):
            usar = cat["no_existen"][mid]
            inf.poner(E, "modulo-no-existe", "Fusion rechaza '%s' (Module Not Found)." % mid, i,
                      "Usar %s." % usar if usar else "Quitarlo o reemplazarlo.")
        elif mid in cat["modulos"]:
            c = cat["modulos"][mid]
            if c.get("versiones") and m.get("version") not in c["versiones"]:
                inf.poner(A, "version", "'%s' va con versión %s; el catálogo conoce %s." % (
                    mid, m.get("version"), ", ".join(map(str, c["versiones"]))), i, "Confirmar la versión en la instancia.")
            if c.get("obsoleto"):
                inf.poner(A, "obsoleto", "'%s' está marcado como obsoleto por Adobe." % mid, i)
            revisar_campos(inf, m, c, i)
        else:
            igual = [x for x in cat["modulos"] if x.lower() == mid.lower()]
            if igual:
                inf.poner(E, "modulo-mayusculas", "'%s' está mal escrito." % mid, i, "Usar %s." % igual[0])
            elif cat["apps"].get(app, {}).get("definicion"):
                cerca = difflib.get_close_matches(mid, [x for x in cat["modulos"] if x.startswith(app + ":")], 3, 0.5)
                inf.poner(E, "modulo-no-existe", "La app '%s' no tiene el módulo '%s'." % (app, mid.split(":")[1]), i,
                          "Parecidos: %s." % ", ".join(cerca) if cerca else "Ver: modulos buscar %s" % app)
            elif app in cat["apps"]:
                inf.poner(A, "modulo-sin-verificar", "'%s': la app existe, pero el catálogo no conoce ese módulo." % mid, i,
                          "Verificarlo con fusion_apps_get o con un export, y enseñárselo al cerebro.")
            else:
                cerca = difflib.get_close_matches(app, list(cat["apps"]), 3, 0.6)
                inf.poner(E, "app-no-existe", "La app '%s' no está en el catálogo de Fusion." % app, i,
                          "Parecidas: %s." % ", ".join(cerca) if cerca else "")
        if not isinstance(m.get("metadata", {}).get("designer"), dict):
            inf.poner(A, "sin-posicion", "El módulo no tiene metadata.designer con x, y.", i)
        revisar_textos(inf, m, i)
        revisar_filtro(inf, m, i)
        en_error = bool(camino) and camino[-1][1] == "error"
        if mid in DIRECTIVAS and not en_error:
            inf.poner(E, "directiva-suelta", "La directiva %s está fuera de una ruta de error (onerror)." % mid, i)
        if m.get("onerror") is not None:
            ult = (m["onerror"] or [{}])[-1]
            if ult.get("module") not in DIRECTIVAS and ult.get("module") != "builtin:BasicRouter":
                inf.poner(N, "error-sin-directiva", "La ruta de error no termina en una directiva: Fusion aplica Ignore.", i)
        if m.get("errorHandler") is not None:
            inf.poner(E, "clave-ignorada", "Fusion ignora la clave 'errorHandler'.", i, "Los manejadores van en 'onerror'.")

    revisar_flujo(inf, bp["flow"], [], porid, cat)
    costo = recorrer_costo(inf, bp["flow"], items, cat)
    revisar_escenario(inf, bp, todos, meta, ajustes, primero, cat)

    orden = {E: 0, A: 1, N: 2}
    inf.hallazgos.sort(key=lambda h: (orden[h["nivel"]], h["regla"], str(h["modulo"])))
    r = {"nombre": bp.get("name"), "modulos": len(todos), "hallazgos": inf.hallazgos}
    if items:
        r["operaciones"] = {"items": items, "por_corrida": costo["ops"], "sleep_segundos": costo["sleep"],
                            "por_modulo": costo["detalle"]}
        if eventos:
            r["operaciones"]["eventos_por_dia"] = eventos
            r["operaciones"]["por_dia"] = costo["ops"] * eventos
    return r


def revisar_campos(inf, m, c, i):
    if not c.get("definicion"):
        return
    for lado in ("parameters", "mapper"):
        tiene = m.get(lado) or {}
        for f in c.get(lado, []):
            if f.get("obligatorio") and "defecto" not in f and f["nombre"] not in tiene and f.get("tipo") not in ("hidden", "html"):
                if f["nombre"] == "webhook" and "hook" in tiene:
                    continue  # la definición lo llama 'webhook'; los blueprints guardan 'hook'
                if f["nombre"] in ("connection", "account", "hook", "webhook", "key", "auth"):
                    inf.poner("nota", "elegir-al-importar", "Falta elegir '%s' después de importar." % f["nombre"], i)
                else:
                    inf.poner("aviso", "campo-obligatorio", "Falta '%s' en %s (obligatorio)." % (f["nombre"], lado), i)
    for k in ("connection", "account", "hook", "key", "auth"):
        if k in (m.get("parameters") or {}) and m["parameters"][k] in (None, "", 0):
            inf.poner("nota", "elegir-al-importar", "Hay que elegir '%s' después de importar." % k, i)


def revisar_filtro(inf, m, i):
    f = m.get("filter")
    if f is None:
        return
    grupos = f.get("conditions") if isinstance(f, dict) else None
    if not isinstance(grupos, list) or not all(isinstance(g, list) for g in grupos):
        inf.poner("error", "filtro-invalido", "'conditions' tiene que ser una lista de grupos, y cada grupo una lista.", i)
        return
    if len(grupos) > 1:
        inf.poner("nota", "filtro-o", "El filtro '%s' tiene %d grupos: basta con que UNO se cumpla (es O, no Y)." % (
            f.get("name", ""), len(grupos)), i, "Si tienen que cumplirse todas, ponerlas en el mismo grupo.")
    for g in grupos:
        for c in g:
            o = c.get("o", "") if isinstance(c, dict) else ""
            if o not in OPERADORES and not OPERADOR.match(str(o)):
                inf.poner("aviso", "operador", "Operador de filtro desconocido: %r." % o, i)


def revisar_textos(inf, m, i):
    mid = m.get("module", "")
    for lado in ("mapper", "parameters", "filter"):
        for ruta, t in textos(m.get(lado)):
            if SECRETO.search(t) or (lado != "filter" and WEBHOOK.search(t)):
                inf.poner("error", "secreto", "Hay una credencial o una URL de webhook escrita en %s.%s." % (lado, ruta), i,
                          "Moverla a una conexión o al llavero de Fusion.")
            if mid == "jsonata:JSONata" and ruta == "expression" and not re.match(r"^\s*\{\{.*\}\}\s*$", t, re.S) and re.search(r"\{\{|\}\}", t):
                inf.poner("aviso", "llaves-jsonata", "La expresión JSONata trae llaves dobles: Fusion las lee como mapeo.", i,
                          "Separarlas con un espacio: } }.")
                continue
            partes = expresiones(t)
            if partes is None:
                if mid != "jsonata:JSONata":
                    inf.poner("error", "llaves", "Las llaves {{ }} no cierran en %s.%s." % (lado, ruta), i)
                continue
            for e in partes:
                limpio = re.sub(r"`[^`]*`", "x", sin_textos(e))
                sinregex = re.sub(r"/(?:\\.|[^/\\;])+/[gimsu]*", "x", limpio)
                if sinregex.count("(") != sinregex.count(")"):
                    inf.poner("error", "parentesis", "Paréntesis sin cerrar en %s.%s: {{%s}}" % (lado, ruta, e[:60]), i)
                for fn in set(re.findall(r"(?<![\w.`])([A-Za-z_]\w*)\s*\(", sinregex)) - FUNCIONES:
                    inf.poner("aviso", "funcion", "'%s()' no está en la lista de funciones de Fusion." % fn, i,
                              "Confirmarla en la documentación o en el panel de mapeo.")
                for a in argumentos(e, "map"):
                    if len(a) >= 4 and not a[3].startswith(("ifempty", '"')) and not re.match(r"^\d+(\.\d+)?$", a[3]):
                        inf.poner("aviso", "map-vacio", "map() filtra por '%s': si llega vacío devuelve TODOS los elementos." % a[3][:40],
                                  i, 'Envolverlo: ifempty(%s; "SIN-VALOR").' % a[3][:40])
                for a in argumentos(e, "replace"):
                    if len(a) >= 2 and re.match(r"^/.+/[a-z]*$", a[1]):
                        inf.poner("error", "regex-sin-comillas", "replace() con la regex sin comillas no reemplaza nada.", i,
                                  'Escribirla entre comillas: "%s".' % a[1][:40])
                if mid == "microsoft-excel:makeApiCall" and ruta.startswith("url") and "encodeURL(" in e:
                    inf.poner("error", "doble-codificacion", "Este módulo ya codifica la URL; encodeURL() la codifica dos veces.", i)
    for k in ("headers", "qs"):
        for h in (m.get("mapper") or {}).get(k) or []:
            if not isinstance(h, dict):
                continue
            nombre = str(h.get("name") or h.get("key") or "")
            if CABECERA_SECRETA.match(nombre) and h.get("value") and "{{" not in str(h["value"]):
                inf.poner("error", "secreto", "La credencial '%s' está escrita en %s." % (nombre, k), i,
                          "Usar el módulo HTTP con llavero (API Key, Basic u OAuth 2.0) o una conexión.")
    if mid == "workfront-workfront:custom":
        qs = [h for h in (m.get("mapper") or {}).get("qs") or [] if isinstance(h, dict)]
        if any("name" in h and "key" not in h for h in qs):
            inf.poner("error", "qs-name", "En la llamada a la API de Workfront los parámetros van con 'key'; con 'name' se ignoran sin error.", i)
        claves = [h.get("key") for h in qs]
        for k in sorted({k for k in claves if k and claves.count(k) > 1}):
            inf.poner("error", "qs-repetido", "El parámetro '%s' está repetido en qs: solo viaja el último valor." % k, i,
                      "Poner el filtro de varios valores en la URL.")


def arriba(pila):
    return {m.get("id") for nivel in pila for m in nivel}


def revisar_flujo(inf, flow, previos, porid, cat):
    """Referencias, routers y agregadores según el camino de cada módulo."""
    vistos = list(previos)
    for pos, m in enumerate(flow):
        i, disponibles = m.get("id"), arriba([vistos])
        for r in sorted(referencias(m)):
            if r not in porid:
                inf.poner("error", "referencia-rota", "Usa {{%d...}} y no hay un módulo con ese id." % r, i)
            elif r not in disponibles and r != i:
                inf.poner("error", "referencia-fuera", "Usa {{%d...}}, que no está antes en este camino." % r, i,
                          "Mover el dato antes del router, o pasarlo con una variable.")
        ali = (m.get("parameters") or {}).get("feeder")
        if ali is not None and ali not in disponibles:
            inf.poner("error", "feeder", "El agregador apunta al módulo %s, que no está antes en el camino." % ali, i)
        if m.get("module") == "builtin:BasicRouter":
            rutas = m.get("routes") or []
            if not rutas:
                inf.poner("error", "router-vacio", "El router no tiene rutas.", i)
            if pos != len(flow) - 1:
                inf.poner("error", "router-no-final", "Hay módulos después del router en el mismo flujo: Fusion no los acepta ahí.", i,
                          "Ponerlos en otra ruta: las rutas corren en orden.")
            resp = (m.get("parameters") or {}).get("else")
            if resp is not None and not (isinstance(resp, int) and 0 <= resp < len(rutas)):
                inf.poner("error", "ruta-respaldo", "parameters.else tiene que ser el índice de una ruta.", i)
            for n, r in enumerate(rutas):
                if not r.get("flow"):
                    inf.poner("aviso", "ruta-vacia", "La ruta %d del router está vacía." % (n + 1), i)
                revisar_flujo(inf, r.get("flow") or [], vistos + [m], porid, cat)
        elif m.get("routes"):
            inf.poner("error", "rutas-sin-router", "Solo builtin:BasicRouter lleva 'routes'.", i)
        if m.get("onerror"):
            revisar_flujo(inf, m["onerror"], vistos + [m], porid, cat)
        vistos.append(m)


def multiplica(m, cat):
    mid = m.get("module", "")
    tipo = cat["modulos"].get(mid, {}).get("tipo")
    return mid in ("builtin:BasicFeeder", "builtin:BasicRepeater") or tipo in ("iterador", "busqueda")


def recorrer_costo(inf, flow, items, cat):
    """Lazos abiertos, trabajo repetido dentro de un lazo y operaciones por corrida (tope, sin descontar filtros)."""
    n, total = items or 1, {"ops": 0, "sleep": 0, "detalle": {}}

    def dentro(flow, lazos, alcance, origen):
        lazos, alcance = list(lazos), set(alcance)
        for pos, m in enumerate(flow):
            mid, i = m.get("module", ""), m.get("id")
            feeder = (m.get("parameters") or {}).get("feeder")
            if feeder is not None and feeder in lazos:
                while lazos and lazos[-1] != feeder:
                    lazos.pop()
                lazos.pop()
                veces = n ** len(lazos)
                alcance = alcance if lazos else set()
            else:
                veces = n ** len(lazos)
            if mid != "builtin:BasicRouter" and mid not in DIRECTIVAS and origen != "error":
                total["ops"] += veces
                total["detalle"][str(i)] = veces
            externo = es_llamada(m, cat)
            if lazos and feeder is None:
                usa = referencias(m)
                if externo and not (usa & alcance) and not m.get("onerror") and es_lectura(m):
                    inf.poner("aviso", "busqueda-repetida", "'%s' está dentro de un iterador y no usa nada de él: hace la misma lectura en cada vuelta." % mid,
                              i, "Sacarla antes del iterador y buscar en memoria con map() o get().")
                elif externo and origen != "error":
                    inf.poner("nota", "llamada-por-item", "'%s' hace una llamada por cada elemento del iterador." % mid, i,
                              "Si la API acepta lotes, agregar y llamar una vez.")
                if mid == "chain:ChainCaller":
                    inf.poner("aviso", "hijo-por-item", "Llama a un escenario hijo por cada elemento.", i,
                              "Llevar la lógica al padre, o fan-out con Fire and Forget y monitoreo aparte.")
                if usa & alcance:
                    alcance.add(i)
            if mid == "util:FunctionSleep":
                seg = str((m.get("mapper") or {}).get("duration") or "")
                total["sleep"] += (int(seg) if seg.isdigit() else 0) * veces
                inf.poner("aviso", "sleep", "Sleep%s: ocupa un worker sin hacer nada." % (" dentro de un iterador" if lazos else ""), i,
                          "Quitarlo; para reintentos usar Break, para esperas el horario.")
            if multiplica(m, cat) and pos < len(flow) - 1:
                lazos.append(i)
                alcance.add(i)
            for r in m.get("routes") or []:
                dentro(r.get("flow") or [], lazos, alcance, origen)
            if m.get("onerror"):
                dentro(m["onerror"], lazos, alcance, "error")

    dentro(flow, [], set(), "")
    return total


INTERNAS = {"builtin", "util", "json", "jsonata", "regexp", "archive", "csv", "xml", "math", "markdown", "gateway", "crypto",
            "jwt", "mime", "image", "draft-js", "lexical", "chain"}


def es_llamada(m, cat):
    return m.get("module", "").split(":")[0] not in INTERNAS


def es_lectura(m):
    mp = m.get("mapper") or {}
    metodo = str(mp.get("method", "")).lower()
    return metodo == "get" if metodo else bool(LECTURA.search(m.get("module", "").split(":")[-1]))


def revisar_escenario(inf, bp, todos, meta, ajustes, primero, cat):
    mods = [m for m, _ in todos]
    nombres = [m.get("module") for m in mods]
    c0 = cat["modulos"].get(primero.get("module"), {})
    instantaneo = primero.get("module") in ("gateway:CustomWebHook", "workfront-workfront:watchEvents", "chain:ChainReceiver") \
        or "hook" in (primero.get("parameters") or {}) or bool(c0.get("instantaneo"))
    if meta and "instant" in meta and bool(meta["instant"]) != instantaneo:
        inf.poner("aviso", "instant", "metadata.instant dice %s, pero el disparador %s instantáneo." % (
            meta["instant"], "es" if instantaneo else "no es"))
    con_error = any(m.get("onerror") for m in mods)
    if not con_error and len(mods) > 1:
        inf.poner("aviso", "sin-errores", "Ningún módulo tiene ruta de error%s." % (
            ", y con disparador instantáneo el escenario se apaga al primer error" if instantaneo else ""),
            arreglo="Agregar onerror al menos en las llamadas externas que escriben.")
    if ajustes.get("confidential"):
        inf.poner("aviso", "confidencial", "'Data is confidential' está encendido: no quedan bundles para depurar.")
    if ajustes.get("dataloss"):
        inf.poner("aviso", "perdida", "'Enable data loss' está encendido: un dato que no se puede guardar se pierde.")
    if ajustes.get("sequential"):
        inf.poner("aviso", "secuencial", "'Sequential processing' está encendido: un solo worker, los eventos hacen fila.",
                  arreglo="Apagarlo salvo que el orden importe.")
    if "gateway:WebhookRespond" in nombres and primero.get("module") != "gateway:CustomWebHook":
        inf.poner("error", "respuesta-sin-webhook", "Hay un Webhook response y el disparador no es un webhook propio.")
    for m in mods:
        mp, i = m.get("mapper") or {}, m.get("id")
        if mp.get("scope") == "execution":
            inf.poner("aviso", "alcance", "Variables con alcance 'execution': se comparten entre bundles de la misma corrida.", i,
                      "Usar 'roundtrip' salvo que se quiera acumular.")
        if m.get("module", "").startswith("http:") and (m.get("parameters") or {}).get("handleErrors") is False:
            inf.poner("aviso", "http-errores", "Con 'Evaluate all states as errors' apagado, un 400 o un 500 pasa como éxito.", i,
                      "handleErrors en true, o revisar statusCode con un filtro.")
        if m.get("module", "").split(":")[0] in ("workfront-mcp", "fusion-mcp", "fusion-aem-mcp", "fusion-marketo-mcp", "firefly-mcp", "mcp"):
            inf.poner("aviso", "ia-herramientas", "Módulo MCP: un campo de herramientas vacío permite TODAS.", i,
                      "En un escenario desatendido, escritura con una selección vacía a propósito.")
        if m.get("module", "").startswith("adobe-cx-coworker"):
            inf.poner("aviso", "ia-coworker", "Coworker no permite restringir herramientas: el límite es el acceso de la cuenta.", i)
    if "chain:ChainCaller" in nombres:
        if "chain:ChainReceiver" in nombres:
            inf.poner("aviso", "cadena-niveles", "Un hijo que llama a otro hijo: Adobe recomienda dos niveles como máximo.")
        for m in mods:
            if m.get("module") == "chain:ChainCaller":
                if (m.get("parameters") or {}).get("fireForget"):
                    inf.poner("nota", "cadena-sin-espera", "Fire and Forget: el padre no sabe si el hijo corrió.", m.get("id"),
                              "Solo con monitoreo aparte.")
                elif ajustes.get("autoCommitTriggerLast"):
                    inf.poner("aviso", "cadena-ctl", "El padre espera al hijo con Commit trigger last encendido: comportamiento sin resolver.",
                              m.get("id"), "Probarlo en un escenario descartable o apagar el ajuste en el padre.")
    if "chain:ChainReceiver" in nombres:
        resp = [(m, c) for m, c in todos if m.get("module") == "chain:ChainRespond"]
        if not resp:
            inf.poner("error", "hijo-sin-respuesta", "El hijo no tiene 'Return response to parent': el padre espera para siempre.")
        elif all(c and c[-1][1] != "error" for _, c in resp) or all(m.get("filter") for m, _ in resp):
            inf.poner("aviso", "hijo-respuesta-parcial", "La respuesta al padre no se alcanza por todos los caminos.")
        if resp and not any(c and c[-1][1] == "error" for _, c in resp):
            inf.poner("aviso", "hijo-sin-respuesta-en-error", "Si el hijo falla, no responde: el padre se queda esperando.",
                      arreglo="Agregar una ruta de error que también responda.")


def imprimir_informe(r):
    marcas = {"error": "ERROR", "aviso": "AVISO", "nota": "NOTA "}
    n = {k: sum(h["nivel"] == k for h in r["hallazgos"]) for k in marcas}
    print("%s: %d módulos, %d errores, %d avisos, %d notas" % (r.get("nombre") or "(sin nombre)", r["modulos"], n["error"], n["aviso"], n["nota"]))
    for h in r["hallazgos"]:
        print("  %s %-24s %s%s" % (marcas[h["nivel"]], h["regla"], "#%s " % h["modulo"] if h["modulo"] is not None else "", h["texto"]))
        if h["arreglo"]:
            print("        arreglo: %s" % h["arreglo"])
    o = r.get("operaciones")
    if o:
        print("Operaciones por corrida con %d elementos por iterador: hasta %s%s" % (
            o["items"], format(o["por_corrida"], ","), "; al día: hasta %s" % format(o["por_dia"], ",") if "por_dia" in o else ""))
        if o["sleep_segundos"]:
            print("Tiempo en Sleep por corrida: %s s" % format(o["sleep_segundos"], ","))
    if not n["error"]:
        print("Sin errores de estructura. Falta validarlo en la instancia (fusion_scenarios_validate_blueprint) y probarlo.")


# ───────────────────────────── documentación de Adobe ─────────────────────────────

def git(*args, cwd=None):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise SystemExit("ERROR de git: %s" % (r.stderr.strip().splitlines() or ["sin detalle"])[-1])
    return r.stdout


def docs_sincronizar():
    if not shutil.which("git"):
        raise SystemExit("ERROR: hace falta git instalado.")
    reg = leer_json(datos() / "docs" / "sincronizaciones.json", {})
    for nombre, (url, patron) in REPOS.items():
        ruta = datos() / "docs" / nombre
        if not (ruta / ".git").exists():
            ruta.parent.mkdir(parents=True, exist_ok=True)
            git("clone", "-q", "--depth", "1", "--filter=blob:none", "--no-checkout", url, str(ruta))
            git("sparse-checkout", "init", "--no-cone", cwd=ruta)
            (ruta / ".git" / "info" / "sparse-checkout").write_text(patron + "\n", encoding="utf-8")
            git("checkout", "-q", "main", cwd=ruta)
            antes = None
        else:
            antes = git("rev-parse", "HEAD", cwd=ruta).strip()
            git("fetch", "-q", "--depth", "1", "origin", "main", cwd=ruta)
            git("checkout", "-q", "--detach", "FETCH_HEAD", cwd=ruta)
        ahora = git("rev-parse", "HEAD", cwd=ruta).strip()
        e = reg.get(nombre, {})
        if antes and antes != ahora:
            e["anterior"] = antes
        e.update(actual=ahora, fecha=hoy(), adobe=git("log", "-1", "--format=%cs", cwd=ruta).strip())
        reg[nombre] = e
        paginas = sum(1 for x in (ruta / "help").rglob("*.md") if x.is_file())
        print("%s: %d páginas, Adobe al %s%s" % (nombre, paginas, e["adobe"], ", con cambios desde la última vez" if antes and antes != ahora else ""))
    escribir_json(datos() / "docs" / "sincronizaciones.json", reg)


def docs_repos(repo):
    nombres = [repo] if repo else list(REPOS)
    listos = [n for n in nombres if (datos() / "docs" / n / "help").is_dir()]
    if not listos:
        raise SystemExit("ERROR: todavía no hay documentación en esta máquina. Correr: docs sincronizar")
    return listos


def docs_buscar(texto, repo, maximo):
    terminos = [plano(t) for t in re.findall(r'"[^"]+"|\S+', texto)]
    terminos = [t.strip('"') for t in terminos if t.strip('"')]
    frase, res = " ".join(terminos), []
    for nombre in docs_repos(repo):
        base = datos() / "docs" / nombre
        for p in (base / "help").rglob("*.md"):
            if not p.is_file():
                continue  # Adobe tiene carpetas que terminan en .md
            crudo = p.read_text(encoding="utf-8", errors="replace")
            bajo = plano(crudo)
            if not all(t in bajo for t in terminos):
                continue
            tit = re.search(r"(?m)^#\s+(.+)$", crudo) or re.search(r"(?m)^title:\s*(.+)$", crudo)
            titulo = tit.group(1).strip() if tit else p.stem
            mejor, lineas = (0, ""), crudo.splitlines()
            for k, l in enumerate(lineas):
                pl = plano(l)
                puntos = sum(t in pl for t in terminos) + (3 if len(terminos) > 1 and frase in pl else 0)
                if puntos > mejor[0] and len(l.strip()) > 20 and not l.startswith(("title:", "description:")):
                    mejor = (puntos, "%d: %s" % (k + 1, re.sub(r"<[^>]+>|\[!\w+ ([^\]]+)\]", lambda m: m.group(1) or " ", l).strip()[:260]))
            viejo = "fusion-releases-20" in str(p) and str(datetime.date.today().year) not in str(p)
            puntos = 6 * sum(t in plano(titulo) for t in terminos) + 3 * sum(t in plano(p.stem) for t in terminos) \
                + 2 * mejor[0] + (10 if len(terminos) > 1 and frase in bajo else 0) + min(sum(bajo.count(t) for t in terminos), 20) / 10 - (6 if viejo or "new-api-version" in p.stem else 0)
            res.append((puntos, nombre, titulo, p.relative_to(base).as_posix(), mejor[1]))
    res.sort(key=lambda r: -r[0])
    print("%d páginas con todos los términos" % len(res))
    for _, nombre, titulo, ruta, linea in res[:maximo]:
        print("\n[%s] %s\n  archivo: %s\n  %s" % (nombre, titulo, datos() / "docs" / nombre / ruta, linea))
    if not res:
        print("Un cero no prueba que Adobe no lo diga: probar en inglés, con menos palabras o con el nombre de la interfaz.")


def docs_novedades(ver):
    reg = leer_json(datos() / "docs" / "sincronizaciones.json", {})
    hubo = False
    for nombre in docs_repos(None):
        e, ruta = reg.get(nombre, {}), datos() / "docs" / nombre
        if not e.get("anterior"):
            print("%s: sin una sincronización anterior para comparar (Adobe al %s)" % (nombre, e.get("adobe")))
            continue
        if ver:
            d = git("diff", "--unified=1", e["anterior"], e["actual"], "--", ver, cwd=ruta)
            if d:
                print(d)
                hubo = True
            continue
        print("== %s: cambios hasta el %s" % (nombre, e["adobe"]))
        for l in git("diff", "--numstat", e["anterior"], e["actual"], "--", "help/**/*.md", cwd=ruta).splitlines():
            mas, menos, archivo = l.split("\t")
            print("  +%s -%s  %s" % (mas, menos, archivo))
            hubo = True
    if hubo and not ver:
        print("\nRevisar con --ver RUTA. Lo que Adobe BORRA también importa: una advertencia que desaparece no prueba que el problema se arregló.")


# ───────────────────────────── aprendizaje ─────────────────────────────

CORREO = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
PRIVADO = {
    "una credencial": SECRETO,
    "una URL de webhook": WEBHOOK,
    "un correo": re.compile(r"(?i)" + CORREO.pattern.replace("@", r"@(?!(?:ejemplo|example)\.(?:com|org)\b)")),
    "un ID de Workfront o de Microsoft": re.compile(r"(?i)\b(?:[0-9a-f]{32}|[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})\b"),
    "el dominio de una instancia": re.compile(r"(?i)\b(?!ejemplo\.)[a-z0-9-]+\.(?:(?:my|preview|sb\d+)\.workfront\.com|(?:sharepoint|atlassian|service-now|salesforce)\.(?:com|net))\b"),
    "el número de un escenario, equipo, conexión o webhook": re.compile(
        r"(?i)\b(?:escenario|scenario|equipo|team|conexi[oó]n|connection|account|webhook|hook|carpeta|folder|organizaci[oó]n)s?(?:[ _]?id)?[\"'`]?[\s:=#(/]{1,4}(?!(?:19|20)\d\d\b)\d{4,}\b"),
}


def nombres_privados():
    """Lo que esta persona marcó como privado. Se lee de su máquina y nunca se copia."""
    try:
        lineas = (datos() / "privado.txt").read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return []
    return [plano(x.strip()) for x in lineas if x.strip() and not x.startswith("#")]


def privado(texto):
    """Qué clase de dato privado hay en un texto. No repite el dato, para no copiarlo a otro lado."""
    hay = [que for que, patron in PRIVADO.items() if patron.search(texto)]
    t = plano(texto)
    nombres = "|".join(map(re.escape, nombres_privados()))
    if nombres and re.search(r"(?<!\w)(?:%s)(?!\w)" % nombres, t):
        hay.append("un nombre de tu lista privado.txt")
    return hay


def buscar_privado(ruta):
    """Revisa un archivo o todos los de una carpeta. Devuelve (archivo, línea, qué hay)."""
    ruta = pathlib.Path(ruta).expanduser()
    if not ruta.exists():
        raise SystemExit("ERROR: no existe %s" % ruta)
    archivos = [ruta] if ruta.is_file() else sorted(
        p for p in ruta.rglob("*") if p.is_file() and not {".git", "node_modules", ".tmp", "__pycache__"} & set(p.relative_to(ruta).parts))
    vistos, hallazgos = 0, []
    for p in archivos:
        try:
            lineas = p.read_text(encoding="utf-8").splitlines()
        except UnicodeDecodeError:
            hallazgos.append((p, 0, ["un archivo que no es texto: revisarlo a mano"]))
            continue
        vistos += 1
        hallazgos += [(p, n, hay) for n, hay in ((n, privado(l)) for n, l in enumerate(lineas, 1)) if hay]
    return vistos, hallazgos


def aprendido_rutas():
    return CONOCIMIENTO / "aprendido.json", datos() / "aprendido.json"


def aprendido():
    r = {}
    for ruta in aprendido_rutas():
        r.update(leer_json(ruta, {}))
    return r


def revisar_nota(texto, fuente, evidencia):
    problemas = []
    if len(texto) < 25:
        problemas.append("el texto es muy corto para servirle a otra persona")
    for nombre, t in (("texto", texto), ("evidencia", evidencia or "")):
        problemas += ["hay %s en %s" % (que, nombre) for que in privado(t)]
    if fuente == "adobe" and not re.search(r"https?://|help/", evidencia or ""):
        problemas.append("una nota de Adobe necesita la página en --evidencia")
    if fuente == "medido" and len(evidencia or "") < 15:
        problemas.append("una nota medida necesita en --evidencia qué se probó y qué dio")
    return problemas


def parecidas(texto, notas):
    a = set(re.findall(r"\w{4,}", plano(texto)))
    for i, n in notas.items():
        if n.get("estado") == "retirado":
            continue
        b = set(re.findall(r"\w{4,}", plano(n["texto"])))
        if a and b and (len(a & b) / min(len(a), len(b)) >= 0.6 or difflib.SequenceMatcher(None, plano(texto), plano(n["texto"])).ratio() > 0.8):
            yield i, n


def aprender_nota(a):
    problemas = revisar_nota(a.texto, a.fuente, a.evidencia)
    if problemas:
        raise SystemExit("No se guardó: " + "; ".join(problemas) + ".")
    notas = aprendido()
    iguales = list(parecidas(a.texto, notas))
    if iguales and not a.nueva:
        print("No se guardó todavía: ya hay notas parecidas. Comparar si dicen lo mismo o se contradicen:")
        for i, n in iguales:
            print("  %s (%s, %s) %s" % (i, n["estado"], n["fecha"], n["texto"]))
        print("Si se contradicen: retirar la vieja. Si es otra cosa: repetir con --nueva.")
        raise SystemExit(3)
    base = "%s-%s" % (a.tema, hoy().replace("-", ""))
    k = 1
    while "%s-%d" % (base, k) in notas:
        k += 1
    ident = "%s-%d" % (base, k)
    local = leer_json(datos() / "aprendido.json", {})
    local[ident] = {"tema": a.tema, "texto": a.texto.strip(), "fuente": a.fuente, "evidencia": (a.evidencia or "").strip(),
                    "fecha": hoy(), "estado": "confirmado" if a.fuente in ("adobe", "medido") else "por verificar"}
    escribir_json(datos() / "aprendido.json", local)
    print("Aprendido %s (%s)" % (ident, local[ident]["estado"]))


def cambiar_nota(ident, **cambios):
    notas = aprendido()
    if ident not in notas:
        raise SystemExit("ERROR: no existe la nota %s" % ident)
    local = leer_json(datos() / "aprendido.json", {})
    local[ident] = {**notas[ident], **cambios, "actualizado": hoy()}
    escribir_json(datos() / "aprendido.json", local)
    print("%s: %s" % (ident, local[ident]["estado"]))


def listar_notas(texto):
    terminos = [plano(t) for t in (texto or "").split()]
    n = 0
    for i, v in sorted(aprendido().items()):
        if v.get("estado") == "retirado" and not texto:
            continue
        if all(t in plano(i + " " + v["texto"] + " " + v["tema"]) for t in terminos):
            n += 1
            print("%s [%s, %s, %s] %s" % (i, v["estado"], v["fuente"], v["fecha"], v["texto"]))
            if v.get("motivo"):
                print("    retirada: %s" % v["motivo"])
    print("%d notas" % n)


def modulos_para_compartir(local, publico, permitidas):
    """Del catálogo de esta máquina, solo lo que describe a Fusion. Lo que alguien nombró en su cuenta se queda."""
    apps, mods, fuera = {}, {}, []
    for mid, m in sorted(local.get("modulos", {}).items()):
        app = mid.split(":")[0]
        if app not in publico["apps"] and app not in permitidas:
            fuera.append("%s: la app no está en el catálogo público. Si no es propia de un cliente, repetir con --app %s" % (mid, app))
            continue
        base = publico["modulos"].get(mid, {})
        if m.get("definicion") or base.get("definicion"):
            # Con la definición de Adobe a mano, un campo que ella no trae es dinámico: lo nombró la cuenta.
            m = {**m, **{lado: [c for c in m.get(lado, []) if c.get("tipo")] for lado in ("parameters", "mapper")}}
        hay = privado(json.dumps(m, ensure_ascii=False))
        if hay:
            fuera.append("%s: hay %s" % (mid, ", ".join(hay)))
            continue
        mods[mid] = m
        apps[app] = local.get("apps", {}).get(app, {})
    return {"apps": apps, "modulos": mods}, fuera


def compartir(repo, permitidas=()):
    plug = pathlib.Path(repo).expanduser().resolve() / "plugins" / "fusion-brain"
    if not (plug / "catalogo" / "modulos.json").is_file():
        raise SystemExit("ERROR: %s no es una copia del repositorio fusion-brain" % repo)
    notas, destino = leer_json(datos() / "aprendido.json", {}), plug / "conocimiento" / "aprendido.json"
    nuevas, rechazadas = 0, []
    total = leer_json(destino, {})
    for i, n in notas.items():
        p = revisar_nota(n["texto"], n["fuente"], n.get("evidencia")) + ["hay %s en el motivo" % q for q in privado(n.get("motivo", ""))]
        if p:
            rechazadas.append("%s: %s" % (i, "; ".join(p)))
        elif total.get(i) != n:
            total[i] = n
            nuevas += 1
    escribir_json(destino, total)
    local = leer_json(datos() / "catalogo-local.json", {"apps": {}, "modulos": {}})
    nuevo, fuera = modulos_para_compartir(local, leer_json(plug / "catalogo" / "modulos.json", {}), permitidas)
    rechazadas += fuera
    mods = sumar_al_catalogo(plug / "catalogo" / "modulos.json", nuevo) if nuevo["modulos"] else []
    print("Copiado a %s: %d notas y %d módulos nuevos" % (plug, nuevas, len(mods)))
    for mid in mods:
        sueltos = [c["nombre"] for lado in ("parameters", "mapper") for c in nuevo["modulos"][mid].get(lado, []) if not c.get("tipo")]
        if sueltos:
            print("  %s, campos sacados de un flujo. Mirar que ninguno sea un nombre puesto por un cliente: %s" % (mid, ", ".join(sueltos)))
    for r in rechazadas:
        print("  fuera: " + r)
    print("Revisar con git diff, subir la versión en plugin.json y abrir el pull request. Aquí no se subió nada.")


# ───────────────────────────── consola ─────────────────────────────

def ver_modulo(mid):
    cat = catalogo()
    if mid in cat.get("no_existen", {}):
        raise SystemExit("'%s' no existe en Fusion. %s" % (mid, "Usar %s" % cat["no_existen"][mid] if cat["no_existen"][mid] else ""))
    m = cat["modulos"].get(mid)
    if not m:
        cerca = difflib.get_close_matches(mid, list(cat["modulos"]), 5, 0.5)
        raise SystemExit("'%s' no está en el catálogo. Parecidos: %s" % (mid, ", ".join(cerca) or "ninguno"))
    print("%s  versión %s  %s  %s" % (mid, "/".join(map(str, m["versiones"])), m.get("tipo", ""), m.get("etiqueta", "")))
    print("origen: %s%s" % ("definición de Adobe" if m.get("definicion") else "blueprints reales",
                            ", visto en un escenario que corrió" if m.get("visto") else ""))
    if m.get("descripcion"):
        print(m["descripcion"])
    for lado in ("parameters", "mapper"):
        print("%s:" % lado)
        for c in m.get(lado, []):
            extra = [c.get("tipo", ""), "OBLIGATORIO" if c.get("obligatorio") else "", c.get("etiqueta", ""),
                     "si " + c["cuando"] if c.get("cuando") else "", "valores: %s" % c["valores"] if c.get("valores") else "",
                     "elementos: %s" % c["elementos"] if c.get("elementos") else "", "defecto: %s" % json.dumps(c["defecto"]) if "defecto" in c else ""]
            print("  %-26s %s" % (c["nombre"], " · ".join(x for x in extra if x)))
        if not m.get(lado):
            print("  (ninguno)")


def buscar_modulos(texto):
    cat, t = catalogo(), [plano(x) for x in texto.split()]
    n = 0
    for mid, m in sorted(cat["modulos"].items()):
        app = cat["apps"].get(mid.split(":")[0], {})
        if all(x in plano(" ".join([mid, m.get("etiqueta", ""), m.get("descripcion", ""), app.get("etiqueta", "")])) for x in t):
            n += 1
            print("%-48s v%-4s %-13s %s" % (mid, "/".join(map(str, m["versiones"])), m.get("tipo", "visto"), m.get("etiqueta", "")))
    sueltas = [a for a, v in cat["apps"].items() if not v.get("definicion") and all(x in plano(a + " " + v.get("etiqueta", "")) for x in t)]
    print("%d módulos" % n)
    if sueltas:
        print("Apps que coinciden sin definición completa: %s. Pedir fusion_apps_get y enseñársela al cerebro." % ", ".join(sorted(sueltas)))


def estado():
    cat, notas = catalogo(), aprendido()
    local = leer_json(datos() / "catalogo-local.json", {"modulos": {}})
    reg = leer_json(datos() / "docs" / "sincronizaciones.json", {})
    print("Catálogo: %d apps, %d con definición completa, %d módulos (%d aprendidos en esta máquina)" % (
        len(cat["apps"]), sum(bool(a.get("definicion")) for a in cat["apps"].values()), len(cat["modulos"]), len(local.get("modulos", {}))))
    vivas = [n for n in notas.values() if n["estado"] != "retirado"]
    print("Aprendido: %d notas, %d por verificar" % (len(vivas), sum(n["estado"] == "por verificar" for n in vivas)))
    if not reg:
        print("Documentación de Adobe: sin bajar. Correr: docs sincronizar")
    for k, e in reg.items():
        dias = (datetime.date.today() - datetime.date.fromisoformat(e["fecha"])).days
        print("Documentación %s: Adobe al %s, sincronizada hace %d días%s" % (k, e["adobe"], dias, ". Conviene actualizarla" if dias > 7 else ""))


def abrir_blueprint(ruta):
    try:
        bp = json.loads(pathlib.Path(ruta).read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        raise SystemExit("ERROR: no existe %s" % ruta)
    except json.JSONDecodeError as e:
        raise SystemExit("ERROR: no es un JSON válido (línea %d, columna %d): %s" % (e.lineno, e.colno, e.msg))
    while isinstance(bp, dict) and "flow" not in bp:
        dentro = next((bp[k] for k in ("data", "response", "scenario", "blueprint") if isinstance(bp.get(k), dict)), None)
        if dentro is None:
            break
        bp = dentro
    return bp


def main(argv=None):
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("estado")
    m = s.add_parser("modulos").add_subparsers(dest="sub", required=True)
    m.add_parser("buscar").add_argument("texto", nargs="+")
    m.add_parser("ver").add_argument("modulo")
    m.add_parser("apps").add_argument("texto", nargs="*")
    v = s.add_parser("validar")
    v.add_argument("archivo")
    v.add_argument("--items", type=int)
    v.add_argument("--eventos", type=int)
    v.add_argument("--json", action="store_true")
    d = s.add_parser("docs").add_subparsers(dest="sub", required=True)
    d.add_parser("sincronizar")
    b = d.add_parser("buscar")
    b.add_argument("texto", nargs="+")
    b.add_argument("--repo", choices=list(REPOS))
    b.add_argument("--max", type=int, default=8)
    d.add_parser("novedades").add_argument("--ver")
    a = s.add_parser("aprender").add_subparsers(dest="sub", required=True)
    n = a.add_parser("nota")
    n.add_argument("--tema", choices=TEMAS, required=True)
    n.add_argument("--texto", required=True)
    n.add_argument("--fuente", choices=("adobe", "medido", "equipo"), required=True)
    n.add_argument("--evidencia", default="")
    n.add_argument("--nueva", action="store_true")
    for x in ("blueprint", "app"):
        q = a.add_parser(x)
        q.add_argument("archivo")
        q.add_argument("--en", help=argparse.SUPPRESS)
    a.add_parser("listar").add_argument("texto", nargs="*")
    q = a.add_parser("confirmar")
    q.add_argument("id")
    q.add_argument("--evidencia", required=True)
    q = a.add_parser("retirar")
    q.add_argument("id")
    q.add_argument("--motivo", required=True)
    q = a.add_parser("compartir")
    q.add_argument("--repo", required=True)
    q.add_argument("--app", action="append", default=[])
    s.add_parser("privado").add_argument("ruta")
    o = p.parse_args(argv)

    if o.cmd == "estado":
        estado()
    elif o.cmd == "modulos":
        if o.sub == "ver":
            ver_modulo(o.modulo)
        elif o.sub == "buscar":
            buscar_modulos(" ".join(o.texto))
        else:
            t = [plano(x) for x in o.texto]
            for k, e in sorted(catalogo()["apps"].items()):
                if all(x in plano(k + " " + e.get("etiqueta", "")) for x in t):
                    print("%-32s %s%s" % (k, e.get("etiqueta", ""), "  (definición completa)" if e.get("definicion") else ""))
    elif o.cmd == "validar":
        r = validar(abrir_blueprint(o.archivo), o.items, o.eventos)
        print(json.dumps(r, ensure_ascii=False, indent=1)) if o.json else imprimir_informe(r)
        return 1 if any(h["nivel"] == "error" for h in r["hallazgos"]) else 0
    elif o.cmd == "docs":
        if o.sub == "sincronizar":
            docs_sincronizar()
        elif o.sub == "buscar":
            docs_buscar(" ".join(o.texto), o.repo, o.max)
        else:
            docs_novedades(o.ver)
    elif o.cmd == "aprender":
        if o.sub == "nota":
            aprender_nota(o)
        elif o.sub in ("blueprint", "app"):
            bp = abrir_blueprint(o.archivo) if o.sub == "blueprint" else json.loads(pathlib.Path(o.archivo).read_text(encoding="utf-8"))
            nuevo = aprender_blueprint(bp) if o.sub == "blueprint" else aprender_app(bp)
            if not nuevo["modulos"]:
                raise SystemExit("ERROR: no encontré módulos que aprender")
            mods = sumar_al_catalogo(o.en or datos() / "catalogo-local.json", nuevo)
            conocidos = set(leer_json(CATALOGO / "modulos.json", {"modulos": {}})["modulos"])
            mods = mods if o.en else [x for x in mods if x not in conocidos]
            print("%d módulos leídos, %d nuevos para el cerebro%s" % (len(nuevo["modulos"]), len(mods), ": " + ", ".join(mods[:20]) if mods else ""))
        elif o.sub == "listar":
            listar_notas(" ".join(o.texto))
        elif o.sub == "confirmar":
            nota = aprendido().get(o.id, {})
            p2 = revisar_nota(nota.get("texto", "x" * 30), "medido", o.evidencia)
            if p2:
                raise SystemExit("No se confirmó: " + "; ".join(p2) + ".")
            cambiar_nota(o.id, estado="confirmado", fuente="medido", evidencia=o.evidencia)
        elif o.sub == "retirar":
            hay = privado(o.motivo)
            if hay:
                raise SystemExit("No se retiró: hay %s en el motivo." % ", ".join(hay))
            cambiar_nota(o.id, estado="retirado", motivo=o.motivo)
        else:
            compartir(o.repo, o.app)
    elif o.cmd == "privado":
        vistos, hallazgos = buscar_privado(o.ruta)
        for archivo, linea, hay in hallazgos:
            print("%s:%d  %s" % (archivo, linea, ", ".join(hay)))
        print("%d archivos revisados, %d hallazgos, %d nombres en tu lista privado.txt" % (vistos, len(hallazgos), len(nombres_privados())))
        return 1 if hallazgos or not vistos else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
