// Checks the translations in pack/: each names every asset and tag of the pack,
// and nothing the pack doesn't have (a renamed asset would lose its own).
//
//   npm run check
import { existsSync, readFileSync, readdirSync } from "node:fs"
import { basename, dirname, join } from "node:path"
import { fileURLToPath } from "node:url"

const ROOT = fileURLToPath(new URL("..", import.meta.url))
const PACK = join(ROOT, "pack/open20-essentials")
const DIR = join(PACK, "data/translations")

const readJson = (path) => JSON.parse(readFileSync(path, "utf8"))

/** An asset's name as Battle Maps lists it, or null for the parts of another one. */
function nameOf(category, path) {
  const stem = basename(path).replace(/\.[^.]+$/, "")
  switch (category) {
    case "walls":
      return stem.endsWith("_end") ? null : stem
    case "materials":
      return stem.includes("border") ? null : stem.replace("_tile", "")
    case "caves":
      return stem === "floor" ? basename(dirname(path)) : null
    case "roofs":
      return stem === "tiles" ? basename(dirname(path)) : null
    default:
      return stem
  }
}

function assetNames() {
  const textures = join(PACK, "textures")
  return Object.fromEntries(
    readdirSync(textures).map((category) => {
      const files = readdirSync(join(textures, category), { recursive: true }).filter((f) => /\.\w+$/.test(f))
      return [category, new Set(files.map((f) => nameOf(category, f)).filter(Boolean))]
    }),
  )
}

function compare(where, names, translated = {}) {
  const missing = [...names].filter((n) => !translated[n]?.trim())
  const extra = Object.keys(translated).filter((n) => !names.has(n))
  return [
    ...missing.map((n) => `${where}: "${n}" isn't translated`),
    ...extra.map((n) => `${where}: "${n}" isn't in the pack`),
  ]
}

const { tags } = readJson(join(PACK, "data/default.dungeondraft_tags"))
const tagNames = new Set(Object.keys(tags).filter((t) => t !== "Colorable"))
const assets = assetNames()
const files = existsSync(DIR) ? readdirSync(DIR) : []
let bad = 0
for (const file of files) {
  const t = readJson(join(DIR, file))
  const categories = new Set([...Object.keys(assets), ...Object.keys(t.assets ?? {})])
  const problems = [
    ...compare("tags", tagNames, t.tags),
    ...[...categories].flatMap((c) => compare(c, assets[c] ?? new Set(), t.assets?.[c])),
  ]
  bad += problems.length
  for (const p of problems) console.error(`${file}: ${p}`)
}
console.log(`${files.length} translations, ${bad} problems`)
if (bad > 0) process.exitCode = 1
