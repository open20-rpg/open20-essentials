# Tipos de mapa

Un tipo de mapa es un JSON que dice con qué se arma (temas, assets,
habitaciones, tamaños) y qué se le puede pedir. Van dentro del pack, en
`pack/open20-essentials/data/maps/`: Open20 Battle Maps los ofrece en
**Generar mapa** y Dungeondraft los ignora. Lo que sabe repartir calles, muros o
cuevas (el motor) está en la app; acá no hay código.

Cada uno son dos archivos con el mismo nombre: `<id>.json` y `<id>.webp`, una
miniatura de 480×360 px de un mapa salido del generador. Los que no tienen
`engine` son compartidos: solo tablas que otros piden con `uses`.

- `base`: lo que usan todos.
- `land`: los terrenos (bosque, desierto, nieve…), con sus árboles, rocas y agua.
- `shores`: costas, y de qué están hechos los barcos.
- `wilds`: los lugares y las cosas que aparecen en caminos y tierras salvajes.

[`schema.json`](schema.json) documenta los campos comunes.

## Las tablas (`data`)

Son del motor que lo dibuja, y cada uno lee las suyas: lo más fácil es partir de
uno que ya use ese motor. Lo que vale para todos:

- `sizes` va por los valores de la opción `size` (`small`, `medium`, `large`,
  `huge`), en casillas. `themes` (o `rings`, `quarters`, `shores`) va por los de
  su opción, y si falta uno se usa el primero.
- Los objetos se nombran con su carpeta (`"Town/Street Lamp"`); los pisos, muros,
  puertas, caminos y techos, solo por su nombre (`"Oak Planks"`).
- Una habitación es el `id` de una receta, con las propiedades que lleva:
  `{ "id": "tavern", "props": { "variant": "rustic" } }`. En `props` va una lista
  cuando se elige una entre varias.
- Un terreno propio parte de uno de `land`: `{ "from": "forest", "woods": 0.4 }`.
- `things` son los assets que el motor pone en un lugar fijo; no puede faltar
  ninguno.

El orden de las listas importa: es de donde sale lo que da cada semilla.

## Verificar

`npm run check` revisa el esquema, que existan los assets y las recetas que
nombra, que las propiedades sean de esa receta y que tenga su miniatura.
