// Checks the kinds of maps in pack/: that each follows maps/schema.json, that
// the assets, rooms and shared files it names are in the pack, and that it has
// its preview.
//
//   npm run check
import { existsSync, readFileSync, readdirSync } from "node:fs"
import { join } from "node:path"
import { fileURLToPath } from "node:url"
import Ajv from "ajv"

const ROOT = fileURLToPath(new URL("..", import.meta.url))
const PACK = join(ROOT, "pack/open20-essentials")
const DIR = join(PACK, "data/maps")
const readJson = (path) => JSON.parse(readFileSync(path, "utf8"))
const isObject = (v) => !!v && typeof v === "object" && !Array.isArray(v)

const recipes = new Map(
  readdirSync(join(PACK, "data/recipes"))
    .filter((f) => f.endsWith(".json"))
    .map((f) => readJson(join(PACK, "data/recipes", f)))
    .map((r) => [r.id, r]),
)
/** Everything an engine may name without its folder. */
const flat = new Set(
  ["tilesets/simple", "walls", "portals", "paths", "terrain", "roofs", "caves"].flatMap((folder) =>
    readdirSync(join(PACK, "textures", folder)).map((f) => f.replace(/\.webp$/, "")),
  ),
)

function propProblems(id, props) {
  const known = recipes.get(id)?.props ?? []
  return Object.entries(props).flatMap(([name, value]) => {
    const prop = known.find((p) => p.id === name)
    if (!prop) return [`"${id}" has no property "${name}"`]
    const fits =
      prop.type === "choice"
        ? prop.options.some((o) => o.id === value)
        : typeof value === (prop.type === "toggle" ? "boolean" : "number")
    return fits ? [] : [`"${id}" can't have its "${name}" set to ${JSON.stringify(value)}`]
  })
}

/** What's named anywhere in a table and isn't in the pack. */
function missing(value, lands) {
  if (typeof value === "string") {
    if (!/^[A-Z]/.test(value)) return []
    const found = value.includes("/") ? existsSync(join(PACK, `textures/objects/${value}.webp`)) : flat.has(value)
    return found ? [] : [`there's no "${value}" in the pack`]
  }
  if (Array.isArray(value)) return value.flatMap((v) => missing(v, lands))
  if (!isObject(value)) return []
  const out = Object.entries(value).flatMap(([key, v]) => (key === "props" && "id" in value ? [] : missing(v, lands)))
  if (typeof value.id === "string") {
    if (!recipes.has(value.id)) return [...out, `there's no room "${value.id}" in the pack`]
    const sets = [value.props ?? [], value.in ? Object.values(value.in) : []].flat()
    out.push(...sets.flatMap((props) => propProblems(value.id, props)))
  }
  if ("from" in value && !(value.from in lands)) out.push(`there's no land "${value.from}"`)
  return out
}

const validate = new Ajv({ allErrors: true, strict: false }).compile(readJson(join(ROOT, "maps/schema.json")))
const names = readdirSync(DIR)
  .filter((f) => f.endsWith(".json"))
  .map((f) => f.replace(/\.json$/, ""))
const maps = new Map(names.map((name) => [name, readJson(join(DIR, `${name}.json`))]))
const lands = maps.get("land")?.data.biomes ?? {}

function problemsOf(name, map) {
  const out = validate(map) ? [] : validate.errors.map((e) => `${e.instancePath || "/"} ${e.message}`)
  if (map.id !== name) out.push(`its id is "${map.id}": it must be the file's name`)
  if (map.engine && !existsSync(join(DIR, `${name}.webp`))) out.push(`no preview (${name}.webp)`)
  for (const used of map.uses ?? [])
    if (!maps.has(used) || maps.get(used).engine) out.push(`there's no shared file "${used}"`)
  return [...out, ...new Set(missing(map.data, lands))]
}

let bad = 0
for (const [name, map] of maps) {
  const problems = problemsOf(name, map)
  if (problems.length > 0) bad++
  for (const p of problems) console.error(`${name}.json: ${p}`)
}
console.log(`${[...maps.values()].filter((m) => m.engine).length} kinds of maps, ${bad} files with problems`)
if (bad > 0) process.exit(1)
