// Corre las expresiones JSONata de las plantillas con el motor real y con entradas hostiles.
// Uso: npm install --no-save jsonata && node pruebas/jsonata.js
const fs = require('fs'), path = require('path'), assert = require('assert');
const jsonata = require('jsonata');
const dir = path.join(__dirname, '..', 'plugins', 'fusion-brain', 'plantillas');
const expr = (archivo, id) => {
  let e;
  const ver = f => f.forEach(m => { if (m.id === id) e = m.mapper.expression; (m.routes || []).forEach(r => ver(r.flow)); ver(m.onerror || []); });
  ver(JSON.parse(fs.readFileSync(path.join(dir, archivo), 'utf8')).flow);
  assert(e, `${archivo} #${id} no tiene expresión`);
  assert(!/\{\{|\}\}/.test(e), `${archivo} #${id}: llaves dobles, Fusion las leería como mapeo`);
  return jsonata(e);
};
const HOSTIL = 'Dice "aprobar"\n} ] , \\ {{1.x}} ñ 你好 </script>';
let n = 0;
const ok = (nombre, f) => Promise.resolve().then(f).then(() => { n++; console.log('ok  ', nombre); });
const claude = o => JSON.stringify(o);

(async () => {
  await ok('webhook: el texto hostil viaja intacto', async () => {
    const r = JSON.parse(await expr('webhook-valida-y-responde.json', 3).evaluate({ id: '7', nombre: HOSTIL }));
    assert.deepStrictEqual(r, { id: '7', nombre: HOSTIL });
  });
  await ok('programado: el texto hostil viaja intacto', async () => {
    const r = JSON.parse(await expr('programado-con-marca.json', 3).evaluate({ id: 'a', nombre: HOSTIL }));
    assert.strictEqual(r.nombre, HOSTIL);
  });
  for (const [k, filas] of [['cero', []], ['una', [{ ID: 'a', name: 'x', plannedCompletionDate: '2026-12-31' }]],
                            ['dos', [{ ID: 'a', name: 'x' }, { ID: 'b', name: HOSTIL }]]])
    await ok(`lote: ${k} fila(s) siempre da una lista`, async () => {
      const r = JSON.parse(await expr('lote-una-llamada.json', 2).evaluate({ filas }));
      assert(Array.isArray(r.items)); assert.strictEqual(r.items.length, filas.length);
    });
  await ok('ia: el pedido es JSON válido y trae el esquema', async () => {
    const r = JSON.parse(await expr('ia-clasifica-con-revision.json', 2).evaluate({ titulo: HOSTIL, descripcion: HOSTIL }));
    assert.strictEqual(r.output_config.format.type, 'json_schema');
    assert.strictEqual(r.output_config.format.schema.additionalProperties, false);
    assert(r.messages[0].content.includes(HOSTIL));
  });
  const lee = (texto, fin = 'end_turn') => expr('ia-clasifica-con-revision.json', 4).evaluate({ texto, fin });
  await ok('ia: lee una respuesta buena', async () => {
    const r = await lee(claude({ categoria: 'diseno', confianza: 'alta', motivo: HOSTIL }));
    assert.deepStrictEqual({ ...r }, { valida: 'si', categoria: 'diseno', confianza: 'alta' });
  });
  for (const [k, t, fin] of [['categoría inventada', claude({ categoria: 'borrar todo', confianza: 'alta', motivo: '' })],
                             ['texto vacío', ''], ['prosa', 'Creo que es diseño'],
                             ['cortada', claude({ categoria: 'diseno', confianza: 'alta', motivo: '' }), 'max_tokens'],
                             ['rechazada', claude({ categoria: 'diseno', confianza: 'alta', motivo: '' }), 'refusal']])
    await ok(`ia: ${k} no se aplica sola`, async () => assert.strictEqual((await lee(t, fin)).valida, 'no'));
  await ok('agente: el texto hostil viaja intacto', async () => {
    const r = JSON.parse(await expr('herramienta-para-agente.json', 5).evaluate({ titulo: HOSTIL, detalle: HOSTIL, clave: 'abcd1234' }));
    assert.deepStrictEqual([r.name, r.description, r.extRefID], [HOSTIL, HOSTIL, 'abcd1234']);
  });
  console.log(`${n} pruebas pasan`);
})().catch(e => { console.error('FALLA', e.message); process.exit(1); });
