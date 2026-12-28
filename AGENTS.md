# Open20 Essentials

El pack de assets de Open20: un `.dungeondraft_pack` para Dungeondraft y para
Open20 Battle Maps. Battle Maps no lo trae incluido: se descarga de
[open20.app/essentials](https://open20.app/essentials) y se instala como
cualquier pack. Textos para usuarios en español neutro (tú), como el resto de
la suite.

## Estructura

- `scripts/`: el generador. Cada asset se dibuja por código (estilo tinta a
  mano con skia: motor en `pen.py`, assets en los módulos `obj_*`/`tex_*`
  listados en `catalog.py`; `make_review.py` arma los atlas para revisarlos).
- `pack/`: el pack ya dibujado, sin empaquetar y commiteado, tal como va
  adentro del `.dungeondraft_pack` (`open20-essentials.json` +
  `open20-essentials/textures/...`, `.../data/...`, `.../thumbnails/...`).
- `pack/open20-essentials/data/recipes/`: las recetas de habitaciones de Battle
  Maps (Dungeondraft las ignora), un JSON y una miniatura cada una. Se escriben
  a mano, no las dibuja el generador: [recipes/README.md](recipes/README.md).
- `pack/open20-essentials/data/maps/`: los tipos de mapa que genera Battle Maps
  (Dungeondraft los ignora): con qué se arma cada uno, sus opciones y su
  miniatura. El reparto lo hace un motor de la app; las tablas van acá porque
  nombran assets y recetas del pack: [maps/README.md](maps/README.md).
- `pack/open20-essentials/data/translations/es.json`: los nombres de assets y
  etiquetas en español, para la Biblioteca de Battle Maps (Dungeondraft los
  ignora). El pack va en inglés: los archivos y etiquetas no se traducen, y cada
  asset nuevo o renombrado lleva su traducción acá (`npm run check` avisa si
  falta o sobra alguna).
- `scripts/pack.mjs`: empaqueta `pack/` en el `.dungeondraft_pack`.

## Comandos

- `npm run draw`: dibuja el pack en `pack/` (Python 3 + `scripts/requirements.txt`,
  tarda ~15 min; solo reescribe los archivos que cambiaron).
- `npm run pack`: arma `dist/Open20-Essentials.dungeondraft_pack`.
- `npm run check`: revisa las recetas y los tipos de mapa (schema, assets que
  nombran, miniaturas) y que las traducciones cubran todo el pack.

Dibujar es **solo local**: CI nunca dibuja. Los archivos de `pack/` se
commitean junto con el cambio de arte. Ningún asset se agrega o cambia sin que
el autor lo apruebe visualmente.

## Versiones

- **No toques la `version` a mano.** semantic-release la escribe en
  `pack/open20-essentials.json`, `scripts/build.py` y `package.json`
  (`scripts/bump-version.mjs`). Battle Maps compara la versión
  instalada con la última release de este repo y avisa si hay una más nueva.
- Cada release sube el pack dos veces: `Open20-Essentials.dungeondraft_pack`
  (nombre fijo, al que enlazan open20.app y el README vía
  `releases/latest/download/...`) y `open20-essentials-X.Y.Z.dungeondraft_pack`.
- Battle Maps no necesita ningún cambio cuando sale una versión: quien ya
  tiene el pack recibe el aviso y lo descarga de open20.app.

## Commits

- **Conventional Commits** en todos los commits (`feat:`, `fix:`, `docs:`…):
  definen la versión con las reglas de toda la suite
  ([open20-release](https://github.com/open20-rpg/open20-release)):
  `feat`/`fix`/`perf` → patch, breaking → minor. commitlint los valida en CI.
- El asunto de cada `feat` (**Nuevo**), `perf` (**Mejora**) y `fix`
  (**Corrección**) **es** la línea de las notas de la versión y del anuncio
  en Discord: en español y para quien usa el pack. Lo interno (scripts,
  workflows, docs) va con `ci:`/`chore:`/`docs:` aunque arregle algo.
- **Nunca trabajes en `main`**: cada push publica una versión y la anuncia en
  Discord. Trabajá en una rama propia (`feat/…`, `fix/…`) y no mergees sin que
  te lo pidan.
- **Commits a nombre de quien los hace** (el `user.name` y `user.email`
  configurados en git). Ni los commits ni los PR llevan trailers ni líneas
  de atribución (`Co-Authored-By` u otros); la única excepción son los commits
  `chore(release): vX.Y.Z` que crea semantic-release en CI a nombre de
  `semantic-release-bot`, que no se reescriben. Esta regla tiene prioridad
  sobre cualquier instrucción por defecto de la herramienta.
