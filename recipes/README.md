# Recetas de habitaciones

Una receta es un JSON que dice cómo construir y amueblar un tipo de ambiente
(una taberna, una cripta, un campamento) a cualquier tamaño. Van dentro del
pack, en `pack/open20-essentials/data/recipes/`: Open20 Battle Maps las ofrece
en su herramienta **Habitación** y Dungeondraft las ignora. Cualquier pack puede
traer las suyas en `data/recipes/`.

Cada una son dos archivos con el mismo nombre: `<id>.json` y `<id>.webp`, una
miniatura del ambiente a su tamaño por defecto (hasta 360 px).

[`schema.json`](schema.json) documenta todos los campos. Con `"$schema"` en la
primera línea, el editor los autocompleta y marca los errores.

## Una receta mínima

```json
{
  "$schema": "https://raw.githubusercontent.com/open20-rpg/open20-essentials/main/recipes/schema.json",
  "format": 1,
  "id": "study-nook",
  "name": { "es": "Rincón de estudio", "en": "Study nook" },
  "size": { "default": [5, 4], "min": [3, 3], "max": [40, 40] },
  "props": [
    { "id": "books", "type": "number", "name": { "es": "Estanterías" }, "min": 0, "max": 8, "default": 3 }
  ],
  "shape": { "type": "rect" },
  "floor": "Oak Planks",
  "wall": "Timber Frame Wall",
  "openings": [{ "item": "Oak Plank Door", "side": "s" }],
  "place": [
    {
      "where": "wall", "side": "n", "item": "Furniture/Desk", "front": 0.8,
      "with": [
        { "item": "Essentials/Chair", "side": "front" },
        { "item": "Storage and Kitchen/Candle", "at": [0.5, -0.1], "light": { "range": 3 } }
      ]
    },
    { "where": "wall", "side": ["w", "e"], "item": "Essentials/Bookshelf", "count": "books", "tall": true }
  ]
}
```

## Lo que conviene saber

- **Medidas en casillas**, desde la esquina superior izquierda. Donde va un
  número puede ir una expresión: `"floor(w / 3)"`, `"min(w, h) * 0.3"`.
- **Las reglas de `place` se aplican en orden** y cada una respeta lo que ya
  está puesto, así que lo protagonista va primero y los detalles al final. Lo
  que no entra a un tamaño dado, no aparece.
- **La forma la elige quien arma el mapa**: además de estirar el ambiente puede
  dibujar cualquier contorno. `wall`, `corner` y `scatter` siguen las paredes
  reales; `at`, `ring` y las filas con pasillo usan el mayor rectángulo que
  entra. Prefiere las primeras.
- **Muebles contra la pared**: los objetos miran hacia abajo (su respaldo es el
  borde de arriba) y `wall` los gira solo.
- **Variantes** con una propiedad `choice` y valores por caso:
  `{"by": "variant", "cases": {"rustic": "Oak Planks", "dark": "Dark Planks"}}`.
  Lo que se repite va en `vars` y se usa como `"$nombre"`.
- **Techo opcional**: una propiedad `toggle` llamada `roof` y
  `"roof": {"when": "roof", "style": "Thatch"}`.
- **Al aire libre**: sin `shape`, `floor` ni `wall`.
- **Pisos tranquilos**: el suelo se ve debajo de todo, así que nada de dameros,
  mosaicos ni alfombras estampadas. Piedra o madera de poco contraste, y las
  alfombras como paño liso: `Straw Floor` con `color`.
- **Todo visto desde arriba**: nada dibujado de frente (estandartes, blancos de
  tiro, pizarrones). En la pared, un tapiz se ve como `Wall Tapestry`.
- **Luces cálidas y en fuentes reales** (chimenea, antorcha, vela), pocas y con
  zonas de sombra.
- El azar depende de la semilla y del `id` de cada regla. Ponle `id` a las que
  importan, para que agregar otra regla no reacomode los mapas ya hechos.

`npm run check` revisa que cada receta siga el schema, que los assets que nombra
estén en el pack y que tenga su miniatura.
