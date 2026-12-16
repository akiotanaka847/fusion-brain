# Mapeo: funciones y JSONata

> (Adobe) es documentación oficial leída en su Markdown fuente; (medido) es comportamiento observado en una instancia real con una prueba que podía fallar. Al 15 de diciembre de 2026.

## Funciones de mapeo

Existen (Adobe), para no inventar otras:

- Generales: `get`, `if`, `ifempty`, `switch`, `omit`, `pick`, `mergeCollections`, `isBlank`, `in`, `ifin`, `case`.
- Texto: `length`, `lower`, `upper`, `capitalize`, `startcase`, `ascii`, `replace`, `trim`, `substring`, `indexOf`, `toBinary`, `toString`, `encodeURL`, `decodeURL`, `escapeHTML`, `escapeMarkdown`, `stripHTML`, `contains`, `split`, `md5`, `sha1`, `sha256`, `sha512`, `base64`, `concat`.
- Arreglos: `join`, `length`, `keys`, `slice`, `merge`, `contains`, `remove`, `add`, `map`, `shuffle`, `sort`, `reverse`, `flatten`, `distinct`, `toCollection`, `toArray`, `arrayDifference`, `arrayElement`, `deDuplicate`, `emptyarray`.
- Fechas: `now`, `timestamp`, `addSeconds`, `addMinutes`, `addHours`, `addDays`, `addWeekDays`, `addMonths`, `addYears`, `dayOfMonth`, `dayOfWeek`, `daysInMonth`, `dateMax`, `dateMin`, `endOfMonth`, `startOfMonth`, `isWeekend`, `weekDayDiff`, `workMinutesDiff`, `formatDate`, `parseDate`.
- Matemáticas: `average`, `ceil`, `floor`, `max`, `min`, `round`, `sum`, `parseNumber`, `formatNumber`, `abs`, `div`, `power`, `sqrt`, `sub`, `prod`.

Trampas (medido):

- `map(arreglo; clave; claveFiltro; valor)` con `valor` vacío **devuelve todos los elementos**. Usa `ifempty(<id>; "SIN-ID")`.
- `replace()` con regex: el patrón va **entre comillas** (`"/[^0-9]/g"`); sin comillas devuelve el texto intacto.
- `split()` descarta el elemento vacío final; para contar separadores, usa la diferencia de longitudes.
- La división en coma flotante no siempre da entero (`2999/3 - 1463/3` dio `511.99999999999994`): envuelve en `round()`.
- Días entre fechas sin paréntesis de agrupación: `round(a / 86400 - b / 86400)`, con `a = formatDate(parseDate(x; "YYYY-MM-DD"; "<zona IANA>"); "X")`.
- Fin de período por meses: `addDays(addMonths(addDays(fecha; 1); m); -1)` cierra bien fines de mes.
- Fecha local: `formatDate(now; "YYYY-MM-DD"; "<zona IANA>")`.
- Dos fechas comparadas como texto crudo no coincidieron ni consigo mismas: formatea las dos (`formatDate(x; "YYYY-MM-DD HH:mm:ss.SSS"; "UTC")`).
- `base64(buffer)` y `toBinary(x; "base64")` van y vuelven byte a byte. Para pasar un archivo descargado como texto: `toString(<módulo>.data)`.
- Huella para verificar un lote: `sha1(join(sort(split(texto; newline)); newline))`.

## JSONata (medido)

- El lector de regex cuenta `(`, `[` y `{` también dentro de una clase: escribe `\(` y `\)` dentro de `[...]`. El error apunta al final del archivo.
- `$substringAfter` devuelve el texto **entero** si no encuentra el separador.
- `$filter` sin coincidencias devuelve "nada", no `[]`. `$map` sobre una lista de un elemento devuelve el elemento suelto: envuelve lo que debe ser lista.
- `[$x]` aplana; para guardar listas de listas usa objetos.
- `$string(null)` escribe la palabra "null".
- Con patrón de texto, `$replace` no interpreta `$1`.
- Definir una función propia con el nombre de una existente (por ejemplo `$min`) la pisa sin error.
- `$round` redondea al par, como Python. Un elemento indefinido se descarta del arreglo.
- No evalúes texto como código: un JSON mal armado volvería ejecutable lo que escribió un usuario.
- En el mapeo de Fusion, el campo `data` acepta un objeto anidado armado con campos del iterador y pasa las colecciones sin convertirlas en texto.
- Una expresión grande no se pega a mano en el blueprint: guárdala como documento, bájala en cada corrida y pásala con `{{toString(<módulo>.data)}}` al campo `expression`. Para cambiarla, sube una versión nueva del mismo documento.
- JSONata puede generar un .xlsx o un .pptx entero como partes de texto que después comprime `archive:PackAggregator`.
