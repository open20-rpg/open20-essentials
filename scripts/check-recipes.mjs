// Checks the room recipes in pack/: that each follows recipes/schema.json, that
// every asset it names is in the pack, and that it has its preview.
//
//   npm run check
import { existsSync, readFileSync, readdirSync } from "node:fs"
import { join } from "node:path"
import { fileURLToPath } from "node:url"
import Ajv from "ajv"

const ROOT = fileURLToPath(new URL("..", import.meta.url))
const PACK = join(ROOT, "pack/open20-essentials")
const DIR = join(PACK, "data/recipes")
const FOLDERS = {
  object: "objects",
  floor: "tilesets/simple",
  wall: "walls",
  portal: "portals",
  path: "paths",
  roof: "roofs",
  light: "lights",
}

const readJson = (path) => JSON.parse(readFileSync(path, "utf8"))
const isObject = (v) => !!v && typeof v === "object" && !Array.isArray(v)
const list = (v) => (v === undefined ? [] : Array.isArray(v) ? v : [v])

/** Every name `value` may end up being, through "$vars" and choices by property. */
function namesIn(value, vars, depth = 0) {
  if (depth > 12) return []
  if (Array.isArray(value)) return value.flatMap((v) => namesIn(v, vars, depth + 1))
  if (isObject(value) && isObject(value.cases)) {
    return [...Object.values(value.cases), ...list(value.else)].flatMap((v) => namesIn(v, vars, depth + 1))
  }
  if (isObject(value)) return namesIn(value.asset, vars, depth + 1)
  if (typeof value !== "string") return []
  if (!value.startsWith("$")) return [value]
  return value.slice(1) in vars ? namesIn(vars[value.slice(1)], vars, depth + 1) : [value]
}

function assetsOf(recipe) {
  const items = (recipe.place ?? []).flatMap((p) => [p, ...(p.with ?? [])])
  const lights = items.flatMap((i) => (isObject(i.light) ? [i.light.style] : []))
  return {
    object: items.map((i) => i.item),
    floor: [recipe.floor, ...(recipe.zones ?? []).map((z) => z.floor), ...(recipe.ground ?? []).map((g) => g.asset)],
    wall: [recipe.wall, ...(recipe.partitions ?? []).map((p) => p.wall)],
    portal: (recipe.openings ?? []).map((o) => o.item),
    path: (recipe.paths ?? []).map((p) => p.asset),
    roof: list(recipe.roof).map((r) => r.style),
    light: lights,
  }
}

function problemsOf(file, validate) {
  const recipe = readJson(join(DIR, file))
  const name = file.replace(/\.json$/, "")
  const out = validate(recipe) ? [] : validate.errors.map((e) => `${e.instancePath || "/"} ${e.message}`)
  if (recipe.id !== name) out.push(`its id is "${recipe.id}": it must be the file's name`)
  if (!existsSync(join(DIR, `${name}.webp`))) out.push(`no preview (${name}.webp)`)
  for (const [kind, values] of Object.entries(assetsOf(recipe))) {
    for (const asset of new Set(namesIn(values, recipe.vars ?? {}))) {
      const path = `textures/${FOLDERS[kind]}/${asset}${kind === "roof" ? "/tiles" : ""}.webp`
      if (!existsSync(join(PACK, path))) out.push(`there's no ${kind} "${asset}" in the pack`)
    }
  }
  return out
}

const validate = new Ajv({ allErrors: true, strict: false }).compile(readJson(join(ROOT, "recipes/schema.json")))
const files = readdirSync(DIR).filter((f) => f.endsWith(".json"))
let bad = 0
for (const file of files) {
  const problems = problemsOf(file, validate)
  if (problems.length > 0) bad++
  for (const p of problems) console.error(`${file}: ${p}`)
}
console.log(`${files.length} recipes, ${bad} with problems`)
if (bad > 0) process.exit(1)
