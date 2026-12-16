"""Pruebas del cerebro. Uso: python3 -m unittest discover -s pruebas"""
import contextlib, copy, io, json, os, pathlib, re, shutil, sys, tempfile, unittest

sys.dont_write_bytecode = True
REPO = pathlib.Path(__file__).resolve().parent.parent
PLUGIN = REPO / "plugins" / "fusion-brain"
sys.path.insert(0, str(PLUGIN / "herramientas"))
import cerebro as c  # noqa: E402


def correr(*args):
    """Devuelve (código, salida). Un SystemExit con texto cuenta como código 1."""
    buf, cod = io.StringIO(), 0
    with contextlib.redirect_stdout(buf):
        try:
            cod = c.main(list(args)) or 0
        except SystemExit as e:
            if isinstance(e.code, int):
                cod = e.code
            else:
                cod = 1
                buf.write(str(e.code))
    return cod, buf.getvalue()


def mod(i, m, v=1, **k):
    d = {"id": i, "module": m, "version": v, "parameters": {}, "mapper": {}, "metadata": {"designer": {"x": 0, "y": 0}}}
    d.update(k)
    return d


def bp(*flow, instant=False, **ajustes):
    s = dict(roundtrips=1, maxErrors=3, autoCommit=True, autoCommitTriggerLast=True, sequential=False, confidential=False, dataloss=False, dlq=False)
    s.update(ajustes)
    return {"name": "x", "flow": list(flow), "metadata": {"instant": instant, "version": 1, "scenario": s, "designer": {"orphans": []}}}


def var(i, valor, **k):
    return mod(i, "util:SetVariable2", mapper={"name": "a", "scope": "roundtrip", "value": valor}, **k)


def wf(i, url="project/search", qs=(), **k):
    return mod(i, "workfront-workfront:custom", 2, parameters={"connection": 1},
               mapper={"url": url, "method": "GET", "headers": [], "qs": list(qs), "body": ""}, **k)


def reglas(b, nivel=None, **k):
    return {h["regla"] for h in c.validar(b, **k)["hallazgos"] if nivel in (None, h["nivel"])}


class ConDatos(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        os.environ["FUSION_BRAIN_DATOS"] = self.tmp

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


class Validador(ConDatos):
    BIEN = [wf(1), mod(2, "builtin:BasicFeeder", mapper={"array": "{{1.body.data}}"}), var(3, "{{2.ID}}")]

    def test_un_blueprint_correcto_no_da_errores(self):
        self.assertEqual(reglas(bp(*self.BIEN), "error"), set())

    def test_cada_trampa_dispara_su_regla(self):
        F = lambda *g: {"name": "f", "conditions": list(g)}
        eq = {"a": "{{1.x}}", "b": "1", "o": "text:equal"}
        feeder = mod(2, "builtin:BasicFeeder", mapper={"array": "{{1.body.data}}"})
        casos = {
            "id-repetido": bp(wf(1), var(1, "a")),
            "modulo-no-existe": bp(wf(1), mod(2, "http:NoExiste", 3)),
            "app-no-existe": bp(wf(1), mod(2, "microsoft-365-excel:addRow")),
            "modulo-mayusculas": bp(wf(1), mod(2, "util:setvariable2")),
            "version": bp(wf(1), mod(2, "util:SetVariable2", 9)),
            "referencia-rota": bp(wf(1), var(2, "{{9.x}}")),
            "referencia-fuera": bp(var(1, "{{2.x}}"), wf(2)),
            "router-no-final": bp(wf(1), mod(2, "builtin:BasicRouter", routes=[{"flow": [var(3, "a")]}]), var(4, "b")),
            "router-vacio": bp(wf(1), mod(2, "builtin:BasicRouter", routes=[])),
            "ruta-respaldo": bp(wf(1), mod(2, "builtin:BasicRouter", parameters={"else": 5}, routes=[{"flow": [var(3, "a")]}])),
            "rutas-sin-router": bp(wf(1), var(2, "a", routes=[{"flow": []}])),
            "feeder": bp(wf(1), mod(2, "builtin:BasicAggregator", parameters={"feeder": 7})),
            "filtro-invalido": bp(wf(1), var(2, "a", filter={"name": "f", "conditions": [eq]})),
            "filtro-o": bp(wf(1), var(2, "a", filter=F([eq], [eq]))),
            "operador": bp(wf(1), var(2, "a", filter=F([{"a": "1", "b": "1", "o": "igual"}]))),
            "llaves": bp(wf(1), var(2, "{{1.x")),
            "parentesis": bp(wf(1), var(2, "{{upper(1.x}}")),
            "funcion": bp(wf(1), var(2, "{{inventada(1.x)}}")),
            "map-vacio": bp(wf(1), var(2, '{{map(1.body.data; "a"; "ID"; 1.x)}}')),
            "regex-sin-comillas": bp(wf(1), var(2, "{{replace(1.x; /[^0-9]/g; emptystring)}}")),
            "qs-repetido": bp(wf(1, qs=[{"key": "a", "value": "1"}, {"key": "a", "value": "2"}])),
            "qs-name": bp(wf(1, qs=[{"name": "a", "value": "1"}])),
            "doble-codificacion": bp(wf(1), mod(2, "microsoft-excel:makeApiCall", 2, parameters={"connection": 1}, mapper={"url": "{{encodeURL(1.x)}}"})),
            "directiva-suelta": bp(wf(1), mod(2, "builtin:Ignore")),
            "clave-ignorada": bp(wf(1, errorHandler={})),
            "respuesta-sin-webhook": bp(wf(1), mod(2, "gateway:WebhookRespond", mapper={"status": "200"})),
            "busqueda-repetida": bp(wf(1), feeder, wf(3, "user/search")),
            "llamada-por-item": bp(wf(1), feeder, wf(3, "task/{{2.ID}}")),
            "sleep": bp(wf(1), mod(2, "util:FunctionSleep", mapper={"duration": "5"})),
            "alcance": bp(wf(1), mod(2, "util:SetVariables", mapper={"variables": [], "scope": "execution"})),
            "instant": bp(wf(1), instant=True),
            "sin-errores": bp(wf(1), var(2, "a")),
            "confidencial": bp(wf(1), confidential=True),
            "secuencial": bp(wf(1), sequential=True),
            "hijo-sin-respuesta": bp(mod(1, "chain:ChainReceiver"), var(2, "a"), instant=True),
            "hijo-por-item": bp(wf(1), feeder, mod(3, "chain:ChainCaller", mapper={"a": "{{2.ID}}"})),
            "cadena-ctl": bp(wf(1), mod(2, "chain:ChainCaller", parameters={"fireForget": False})),
            "ia-herramientas": bp(wf(1), mod(2, "workfront-mcp:x")),
            "llaves-jsonata": bp(wf(1), mod(2, "jsonata:JSONata", mapper={"data": "x", "expression": '{"a": {"b": 1}}'})),
            "sin-flujo": {"name": "x"},
            "ajuste-desconocido": bp(wf(1), zzz=1),
            "perdida": bp(wf(1), dataloss=True),
            "sin-ajustes": {"name": "x", "flow": [wf(1)], "metadata": {"designer": {}}},
            "sin-metadata": {"name": "x", "flow": [wf(1)]},
            "sin-nombre": {**bp(wf(1)), "name": ""},
            "nombre-largo": {**bp(wf(1)), "name": "n" * 121},
            "muchos-modulos": bp(*[var(i, "a") for i in range(1, 153)]),
            "tamano": bp(var(1, "a" * (4 * 1024 * 1024))),
            "id-invalido": bp(wf("uno")),
            "modulo-invalido": bp(wf(1), mod(2, "sin dos puntos")),
            "sin-posicion": bp(wf(1, metadata={})),
            "campo-obligatorio": bp(wf(1), mod(2, "http:ActionSendData", 3, parameters={"handleErrors": True})),
            "http-errores": bp(wf(1), mod(2, "http:ActionSendData", 3, parameters={"handleErrors": False})),
            "ruta-vacia": bp(wf(1), mod(2, "builtin:BasicRouter", routes=[{"flow": []}])),
            "error-sin-directiva": bp(wf(1, onerror=[var(2, "a")])),
            "ia-coworker": bp(wf(1), mod(2, "adobe-cx-coworker:x")),
            "cadena-sin-espera": bp(wf(1), mod(2, "chain:ChainCaller", parameters={"fireForget": True})),
            "cadena-niveles": bp(mod(1, "chain:ChainReceiver"), mod(2, "chain:ChainCaller"), mod(3, "chain:ChainRespond"), instant=True),
            "hijo-sin-respuesta-en-error": bp(mod(1, "chain:ChainReceiver"), mod(2, "chain:ChainRespond"), instant=True),
            "hijo-respuesta-parcial": bp(mod(1, "chain:ChainReceiver"), mod(2, "chain:ChainRespond", filter=F([eq])), instant=True),
        }
        for regla, b in casos.items():
            with self.subTest(regla):
                self.assertIn(regla, reglas(b))
                if b.get("flow"):
                    self.assertNotIn(regla, reglas(bp(*self.BIEN)) - {"sin-errores"})

    def test_ninguna_regla_sin_prueba(self):
        codigo = (PLUGIN / "herramientas/cerebro.py").read_text("utf-8")
        yo = pathlib.Path(__file__).read_text("utf-8")
        todas = set(re.findall(r'poner\(\s*(?:E|A|N|"error"|"aviso"|"nota"),\s*"([a-z0-9-]+)"', codigo))
        self.assertGreater(len(todas), 50)
        self.assertEqual({r for r in todas if '"%s"' % r not in yo}, set())

    def test_modulo_obsoleto(self):
        obsoleto = next((k for k, m in c.catalogo()["modulos"].items() if m.get("obsoleto")), None)
        if obsoleto is None:
            c.escribir_json(pathlib.Path(self.tmp) / "catalogo-local.json",
                            {"apps": {}, "modulos": {"util:Viejo": {"versiones": [1], "parameters": [], "mapper": [], "obsoleto": True, "definicion": True}}})
            obsoleto = "util:Viejo"
        self.assertIn("obsoleto", reglas(bp(wf(1), mod(2, obsoleto))))

    def test_credenciales(self):
        for nombre, valor in (("Authorization", "Bearer " + "a1B2" * 8), ("x-api-key", "clave-cualquiera"), ("X", "sk-" + "a" * 24)):
            m = mod(2, "http:ActionSendData", 3, mapper={"url": "https://a.b", "headers": [{"name": nombre, "value": valor}]})
            self.assertIn("secreto", reglas(bp(wf(1), m)))
        m = mod(2, "http:ActionSendData", 3, mapper={"url": "https://a.b", "headers": [{"name": "Accept", "value": "application/json"}]})
        self.assertNotIn("secreto", reglas(bp(wf(1), m)))

    def test_una_lectura_que_usa_el_item_no_es_repetida(self):
        b = bp(wf(1), mod(2, "builtin:BasicFeeder", mapper={"array": "{{1.body.data}}"}), var(3, "{{2.ID}}"), wf(4, "user/{{3.a}}"))
        self.assertNotIn("busqueda-repetida", reglas(b))

    def test_el_agregador_cierra_el_lazo(self):
        b = bp(wf(1), mod(2, "builtin:BasicFeeder", mapper={"array": "{{1.body.data}}"}), var(3, "{{2.ID}}"),
               mod(4, "builtin:BasicAggregator", parameters={"feeder": 2}), var(5, "fin"))
        self.assertEqual(c.validar(b, 10)["operaciones"]["por_corrida"], 1 + 1 + 10 + 1 + 1)

    def test_blueprint_trampa_del_repositorio(self):
        r = c.validar(json.loads((REPO / "execution/eval-agente/blueprint-trampa.json").read_text("utf-8")), 200, 30)
        esperado = {"busqueda-repetida", "sleep", "llamada-por-item", "map-vacio", "regex-sin-comillas", "alcance", "filtro-o",
                    "sin-errores", "secuencial", "confidencial", "elegir-al-importar"}
        self.assertLessEqual(esperado, {h["regla"] for h in r["hallazgos"]})
        self.assertEqual((r["operaciones"]["por_corrida"], r["operaciones"]["sleep_segundos"]), (802, 1000))


class Repositorio(ConDatos):
    def test_plantillas_sin_errores_ni_avisos(self):
        for p in sorted((PLUGIN / "plantillas").glob("*.json")):
            with self.subTest(p.name):
                b = json.loads(p.read_text("utf-8"))
                self.assertEqual(reglas(b, "error") | reglas(b, "aviso"), set())

    def test_lo_que_el_agente_nombra_existe(self):
        textos = {p: p.read_text("utf-8") for p in [PLUGIN / "agents/fusion-experto.md", *(PLUGIN / "skills").rglob("*.md"), *(PLUGIN / "conocimiento").glob("*.md")]}
        for p, t in textos.items():
            for n in re.findall(r"`(?:plantillas/|conocimiento/)?([a-z-]+\.(?:md|json))`", t):
                if n in ("plugin.json", "archivo.json", "export.json", "respuesta.json"):
                    continue
                self.assertTrue((PLUGIN / "plantillas" / n).exists() or (PLUGIN / "conocimiento" / n).exists(), "%s nombra %s" % (p.name, n))

    def test_los_modulos_que_nombran_las_guias_estan_en_el_catalogo(self):
        cat = c.catalogo()
        for p in [PLUGIN / "agents/fusion-experto.md", *(PLUGIN / "conocimiento").glob("*.md")]:
            for m in set(re.findall(r"`([a-z0-9-]+:[A-Za-z][A-Za-z0-9]+)`", p.read_text("utf-8"))):
                if m.split(":")[0] in cat["apps"] or m in cat["no_existen"]:
                    self.assertTrue(m in cat["modulos"] or m in cat["no_existen"], "%s nombra %s" % (p.name, m))

    def test_nada_privado_en_el_repositorio(self):
        vistos, hallazgos = c.buscar_privado(REPO)
        self.assertGreater(vistos, 30)  # un cero sobre cero archivos no probaría nada
        self.assertEqual([(p.name, n, hay) for p, n, hay in hallazgos], [])

    def test_solo_dominios_publicos(self):
        """Un dominio nuevo se agrega aquí a mano, después de mirar que no sea de un cliente."""
        publicos = {"experienceleague.adobe.com", "github.com", "mcp.workfront.adobe.com", "mcp.fusion.adobe.com", "hook.fusion.adobe.com",
                    "app.workfrontfusion.com", "app-eu.workfrontfusion.com", "api.anthropic.com", "generativelanguage.googleapis.com",
                    "api.ejemplo.com", "crm.ejemplo.com", "ejemplo.my.workfront.com", "a.b"}
        hay = set()
        for p in REPO.rglob("*"):
            if p.is_file() and p.suffix in (".md", ".json", ".py", ".js", ".yml") and not {".git", "node_modules", ".tmp"} & set(p.relative_to(REPO).parts):
                hay |= set(re.findall(r"https?://([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)", p.read_text("utf-8")))
        self.assertIn("github.com", hay)
        self.assertEqual(hay - publicos, set())

    def test_notas_del_equipo_bien_formadas(self):
        for i, n in json.loads((PLUGIN / "conocimiento/aprendido.json").read_text("utf-8")).items():
            self.assertIn(n["tema"], c.TEMAS)
            if n["fuente"] != "equipo":
                self.assertEqual(c.revisar_nota(n["texto"], n["fuente"], n.get("evidencia")), [], i)


class Aprendizaje(ConDatos):
    BUENA = ["aprender", "nota", "--tema", "webhooks", "--fuente", "medido", "--texto", "Un webhook clonado de Workfront comparte la suscripción del original.",
             "--evidencia", "Se clonó uno y los dos mostraron la misma suscripción."]

    def con(self, **cambios):
        a = list(self.BUENA)
        for k, v in cambios.items():
            a[a.index("--" + k) + 1] = v
        return a

    def test_guarda_y_lista(self):
        self.assertEqual(correr(*self.BUENA)[0], 0)
        self.assertIn("suscripción del original", correr("aprender", "listar", "webhook")[1])

    def test_no_duplica(self):
        correr(*self.BUENA)
        cod, sal = correr(*self.con(texto="Un webhook de Workfront que se clona comparte la suscripción del original."))
        self.assertEqual(cod, 3)
        self.assertIn("parecidas", sal)
        self.assertEqual(correr(*self.BUENA, "--nueva")[0], 0)

    def test_rechaza_lo_que_no_debe_entrar(self):
        base = "Para conectar el sistema se usa este dato que sirve a todos: "
        for malo in ("Bearer " + "a1B2" * 8, "https://hook.fusion.adobe.com/" + "a1b2" * 8, "persona@" + "empresa.com", "ab" * 16):
            self.assertEqual(correr(*self.con(texto=base + malo))[0], 1, malo[:20])
        self.assertEqual(correr(*self.con(evidencia="sí"))[0], 1)
        self.assertEqual(correr(*self.con(fuente="adobe", evidencia="lo leí en la página de Adobe"))[0], 1)
        self.assertEqual(c.aprendido(), {})

    def test_lo_contado_queda_por_verificar_hasta_probarlo(self):
        correr(*self.con(fuente="equipo", evidencia=""))
        i = next(iter(c.aprendido()))
        self.assertEqual(c.aprendido()[i]["estado"], "por verificar")
        self.assertEqual(correr("aprender", "confirmar", i, "--evidencia", "no")[0], 1)
        self.assertEqual(correr("aprender", "confirmar", i, "--evidencia", "Se probó en un escenario descartable y pasó.")[0], 0)
        self.assertEqual(c.aprendido()[i]["estado"], "confirmado")
        correr("aprender", "retirar", i, "--motivo", "Adobe lo cambió")
        self.assertNotIn(i, correr("aprender", "listar")[1])
        self.assertIn("Adobe lo cambió", correr("aprender", "listar", "webhook")[1])

    def test_aprende_modulos_sin_guardar_valores(self):
        b = bp(wf(1), mod(2, "slack:CreateMessage", 4, parameters={"account": 987}, mapper={"text": "dato privado", "DE:Campo del cliente": "x"}))
        self.assertIn("modulo-sin-verificar", reglas(b))
        f = pathlib.Path(self.tmp) / "export.json"
        f.write_text(json.dumps({"response": {"blueprint": b}}), "utf-8")
        self.assertIn("slack:CreateMessage", correr("aprender", "blueprint", str(f))[1])
        crudo = (pathlib.Path(self.tmp) / "catalogo-local.json").read_text("utf-8")
        for privado in ("dato privado", "Campo del cliente", "987"):
            self.assertNotIn(privado, crudo)
        self.assertNotIn("modulo-sin-verificar", reglas(b))

    def test_compartir_deja_todo_en_la_copia_y_no_toca_el_plugin(self):
        copia = pathlib.Path(self.tmp) / "repo"
        shutil.copytree(PLUGIN, copia / "plugins" / "fusion-brain")
        antes = (PLUGIN / "conocimiento/aprendido.json").read_text("utf-8")
        correr(*self.BUENA)
        cod, sal = correr("aprender", "compartir", "--repo", str(copia))
        self.assertEqual(cod, 0, sal)
        self.assertIn("suscripción del original", (copia / "plugins/fusion-brain/conocimiento/aprendido.json").read_text("utf-8"))
        self.assertEqual((PLUGIN / "conocimiento/aprendido.json").read_text("utf-8"), antes)

    def test_el_control_de_privacidad_ve_cada_trampa(self):
        trampas = {
            "una credencial": ["Authorization: Bearer " + "a1B2" * 8, "AIza" + "x" * 35],
            "una URL de webhook": ["https://hook.fusion.adobe.com/" + "a1b2" * 8],
            "un correo": ["escribir a persona@" + "empresa.com"],
            "un ID de Workfront o de Microsoft": ["ab" * 16, "AB" * 16, "0a1b2c3d-" + "1111-2222-3333-" + "0a1b2c3d4e5f"],
            "el dominio de una instancia": ["https://acme." + "my.workfront.com/login", "acme." + "sharepoint.com/sites/x"],
            "el número de un escenario, equipo, conexión o webhook": ["el escenario " + "123456", '"connection": ' + "98765", "teamId=" + "13579"],
        }
        self.assertEqual(set(trampas), set(c.PRIVADO))
        for que, textos in trampas.items():
            for t in textos:
                self.assertIn(que, c.privado(t), que)
        for bueno in ("https://ejemplo.my.workfront.com", "ana@ejemplo.com", "el equipo 2026 trabaja", "una operación corta a los 40 segundos", '"connection": 1'):
            self.assertEqual(c.privado(bueno), [], bueno)

    def test_lista_de_nombres_privados(self):
        texto = "En Pinturas Andinas el webhook clonado comparte la suscripción del original."
        self.assertEqual(c.privado(texto), [])
        (pathlib.Path(self.tmp) / "privado.txt").write_text("# clientes\nPINTURAS ANDINAS\n", "utf-8")
        cod, sal = correr(*self.con(texto=texto))
        self.assertEqual(cod, 1)
        self.assertNotIn("Andinas", sal)
        self.assertEqual(c.privado("Las pinturas andinasas no son ese nombre"), [])

    def test_privado_revisa_una_carpeta(self):
        d = pathlib.Path(self.tmp) / "carpeta"
        d.mkdir()
        self.assertEqual(correr("privado", str(d))[0], 1)  # vacía: no revisó nada, no es un visto bueno
        (d / "bien.md").write_text("Un filtro va antes de la llamada.", "utf-8")
        self.assertEqual(correr("privado", str(d))[0], 0)
        (d / "captura.png").write_bytes(b"\x89PNG\xff\xfe")
        cod, sal = correr("privado", str(d))
        self.assertEqual(cod, 1)
        self.assertIn("captura.png", sal)

    def test_el_motivo_de_retirar_tambien_se_revisa(self):
        correr(*self.BUENA)
        i = next(iter(c.aprendido()))
        self.assertEqual(correr("aprender", "retirar", i, "--motivo", "lo pidió persona@" + "empresa.com")[0], 1)
        self.assertEqual(c.aprendido()[i]["estado"], "confirmado")

    def test_compartir_no_saca_lo_que_nombro_una_cuenta(self):
        copia = pathlib.Path(self.tmp) / "repo"
        shutil.copytree(PLUGIN, copia / "plugins" / "fusion-brain")
        b = bp(mod(1, "json:CreateJSON", mapper={"salario_de_ana": "x"}), mod(2, "app-de-un-cliente:Crear", mapper={"a": 1}),
               mod(3, "slack:CreateMessageNuevo", mapper={"canal": "x"}))
        f = pathlib.Path(self.tmp) / "export.json"
        f.write_text(json.dumps(b), "utf-8")
        correr("aprender", "blueprint", str(f))
        self.assertIn("salario_de_ana", (pathlib.Path(self.tmp) / "catalogo-local.json").read_text("utf-8"))
        cod, sal = correr("aprender", "compartir", "--repo", str(copia))
        destino = copia / "plugins/fusion-brain/catalogo/modulos.json"
        self.assertEqual(cod, 0, sal)
        crudo = destino.read_text("utf-8")
        self.assertNotIn("salario_de_ana", crudo)
        self.assertNotIn("app-de-un-cliente", crudo)
        self.assertIn("slack:CreateMessageNuevo", crudo)
        self.assertIn("app-de-un-cliente", sal)
        self.assertIn("canal", sal)
        correr("aprender", "compartir", "--repo", str(copia), "--app", "app-de-un-cliente")
        self.assertIn("app-de-un-cliente", destino.read_text("utf-8"))

    def test_json_roto_dice_donde(self):
        f = pathlib.Path(self.tmp) / "malo.json"
        f.write_text('{"flow": [}', "utf-8")
        cod, sal = correr("validar", str(f))
        self.assertEqual(cod, 1)
        self.assertIn("línea 1", sal)


if __name__ == "__main__":
    unittest.main()
