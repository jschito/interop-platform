/**
 * Generate the platform's logo in every form it is used — the SVGs, the PNG
 * icons, favicon.ico and site.webmanifest.
 *
 *   node scripts/build-icons.mjs
 *
 * Run by hand after changing the mark below and commit the results. The outputs
 * are checked in, so neither the Docker build nor `npm ci` needs this.
 *
 * The mark is two different shapes that share a core: a square and a circle —
 * two data models — and what both of them can express. Neither gives up its own
 * form for it, which is what interoperability means here.
 * It is defined once, here, as geometry. The SVGs are written from it and the
 * PNGs are rasterised from it, so they cannot drift apart, and nothing in this
 * file goes outside Node's standard library.
 *
 * The logo was made for this project and is released with it under the MIT
 * licence. It is not a trade mark of anyone; an operator may replace it.
 */

import { deflateSync } from 'node:zlib'
import { mkdirSync, writeFileSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const here = dirname(fileURLToPath(import.meta.url))
const publicDir = resolve(here, '..', 'public')
const docsDir = resolve(here, '..', '..', 'docs', 'assets')
mkdirSync(publicDir, { recursive: true })
mkdirSync(docsDir, { recursive: true })

// ---------------------------------------------------------------- the mark

/** Drawn on a 64 × 64 field. */
const FIELD = 64
const SQUARE = { x: 4, y: 4, size: 36, radius: 9 }
const CIRCLE = { cx: 40, cy: 40, r: 20 }

const BLUE = '#1c7ed6'
const TEAL = '#12b886'
const NAVY = '#0b3b82'
/** The browser/OS theme colour, and the colour of the wordmark. */
const THEME_COLOUR = BLUE
/** iOS composites a transparent touch icon onto black, so it gets paper white. */
const PAPER = [0xff, 0xff, 0xff]

const rgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16))

function inSquare(x, y) {
  const { x: x0, y: y0, size, radius } = SQUARE
  if (x < x0 || y < y0 || x > x0 + size || y > y0 + size) return false
  // Distance to the inner rectangle the corner circles are centred on.
  const dx = Math.max(x0 + radius - x, 0, x - (x0 + size - radius))
  const dy = Math.max(y0 + radius - y, 0, y - (y0 + size - radius))
  return dx * dx + dy * dy <= radius * radius
}

const inDisc = ({ cx, cy, r }, x, y) => (x - cx) ** 2 + (y - cy) ** 2 <= r * r

/** The colour of the mark at a point of the field, or null outside it. */
function colourAt(x, y) {
  const square = inSquare(x, y)
  const circle = inDisc(CIRCLE, x, y)
  if (square && circle) return NAVY
  if (square) return BLUE
  if (circle) return TEAL
  return null
}

function markSvg() {
  const { x, y, size, radius } = SQUARE
  const square = `x="${x}" y="${y}" width="${size}" height="${size}" rx="${radius}"`
  const circle = `cx="${CIRCLE.cx}" cy="${CIRCLE.cy}" r="${CIRCLE.r}"`
  return [
    `<defs><clipPath id="interop-square"><rect ${square}/></clipPath></defs>`,
    `<rect ${square} fill="${BLUE}"/>`,
    `<circle ${circle} fill="${TEAL}"/>`,
    `<circle ${circle} fill="${NAVY}" clip-path="url(#interop-square)"/>`,
  ].join('\n  ')
}

const logoSvg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${FIELD} ${FIELD}" role="img" aria-label="Interop">
  <title>Interop</title>
  ${markSvg()}
</svg>
`

/**
 * Mark and name, for the README. The name is live text in the reader's system
 * font — no font is bundled — in a blue that holds on a white and on a dark page.
 */
const wordmarkSvg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 268 ${FIELD}" width="268" height="${FIELD}" role="img" aria-label="Interop">
  <title>Interop</title>
  ${markSvg()}
  <text x="78" y="46" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif" font-size="44" font-weight="700" letter-spacing="-1" fill="${BLUE}">interop</text>
</svg>
`

// ------------------------------------------------------------- rasterising

/**
 * Rasterise the mark at one size by supersampling: every pixel is the average
 * of SAMPLES × SAMPLES points of the geometry, which is what anti-aliases the
 * curves. Each size is drawn from the geometry itself, not scaled down from a
 * larger image, so the 16px icon is as sharp as the shapes allow.
 *
 * `scale` shrinks the mark around the centre (the touch icon needs a margin).
 * Colour is averaged premultiplied by alpha, so no fringe forms at the edges.
 */
const SAMPLES = 8

function rasterise(size, { scale = 1 } = {}) {
  const out = Buffer.alloc(size * size * 4)
  for (let py = 0; py < size; py += 1) {
    for (let px = 0; px < size; px += 1) {
      let r = 0
      let g = 0
      let b = 0
      let covered = 0
      for (let sy = 0; sy < SAMPLES; sy += 1) {
        const y = (((py + (sy + 0.5) / SAMPLES) / size - 0.5) / scale + 0.5) * FIELD
        for (let sx = 0; sx < SAMPLES; sx += 1) {
          const x = (((px + (sx + 0.5) / SAMPLES) / size - 0.5) / scale + 0.5) * FIELD
          const colour = colourAt(x, y)
          if (!colour) continue
          const [cr, cg, cb] = rgb(colour)
          r += cr
          g += cg
          b += cb
          covered += 1
        }
      }
      const o = (py * size + px) * 4
      if (covered > 0) {
        out[o] = Math.round(r / covered)
        out[o + 1] = Math.round(g / covered)
        out[o + 2] = Math.round(b / covered)
      }
      out[o + 3] = Math.round((covered / (SAMPLES * SAMPLES)) * 255)
    }
  }
  return out
}

/** Flatten transparency onto a solid colour, for the iOS touch icon. */
function onBackground(rgba, colour) {
  const out = Buffer.from(rgba)
  for (let i = 0; i < out.length; i += 4) {
    const alpha = out[i + 3] / 255
    for (let c = 0; c < 3; c += 1) {
      out[i + c] = Math.round(out[i + c] * alpha + colour[c] * (1 - alpha))
    }
    out[i + 3] = 255
  }
  return out
}

// ------------------------------------------------------------ png encoding

const CRC_TABLE = (() => {
  const table = new Int32Array(256)
  for (let n = 0; n < 256; n += 1) {
    let c = n
    for (let k = 0; k < 8; k += 1) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1
    table[n] = c
  }
  return table
})()

function crc32(buf) {
  let c = -1
  for (let i = 0; i < buf.length; i += 1) c = CRC_TABLE[(c ^ buf[i]) & 0xff] ^ (c >>> 8)
  return (c ^ -1) >>> 0
}

function chunk(type, data) {
  const length = Buffer.alloc(4)
  length.writeUInt32BE(data.length, 0)
  const body = Buffer.concat([Buffer.from(type, 'ascii'), data])
  const crc = Buffer.alloc(4)
  crc.writeUInt32BE(crc32(body), 0)
  return Buffer.concat([length, body, crc])
}

function encodePng(rgba, size) {
  const ihdr = Buffer.alloc(13)
  ihdr.writeUInt32BE(size, 0)
  ihdr.writeUInt32BE(size, 4)
  ihdr.writeUInt8(8, 8) // bit depth
  ihdr.writeUInt8(6, 9) // colour type: RGBA
  // compression 0, filter 0, interlace 0 — the remaining bytes are already zero.

  // One filter byte (0 = None) in front of every scanline.
  const raw = Buffer.alloc(size * (size * 4 + 1))
  for (let y = 0; y < size; y += 1) {
    raw[y * (size * 4 + 1)] = 0
    rgba.copy(raw, y * (size * 4 + 1) + 1, y * size * 4, (y + 1) * size * 4)
  }

  return Buffer.concat([
    Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]),
    chunk('IHDR', ihdr),
    chunk('IDAT', deflateSync(raw, { level: 9 })),
    chunk('IEND', Buffer.alloc(0)),
  ])
}

// ------------------------------------------------------------ ico assembly

/**
 * A 6-byte header, one 16-byte directory entry per image, then the payloads.
 * Storing PNGs rather than BMPs has been supported since Windows Vista and
 * keeps the file a fraction of the size.
 */
function buildIco(images) {
  const header = Buffer.alloc(6)
  header.writeUInt16LE(0, 0)
  header.writeUInt16LE(1, 2)
  header.writeUInt16LE(images.length, 4)

  let offset = 6 + images.length * 16
  const entries = images.map(({ size, data }) => {
    const entry = Buffer.alloc(16)
    entry.writeUInt8(size >= 256 ? 0 : size, 0) // 0 encodes 256
    entry.writeUInt8(size >= 256 ? 0 : size, 1)
    entry.writeUInt16LE(1, 4) // colour planes
    entry.writeUInt16LE(32, 6) // bits per pixel
    entry.writeUInt32LE(data.length, 8)
    entry.writeUInt32LE(offset, 12)
    offset += data.length
    return entry
  })

  return Buffer.concat([header, ...entries, ...images.map((i) => i.data)])
}

// -------------------------------------------------------------------- main

writeFileSync(join(publicDir, 'favicon.svg'), logoSvg, 'utf-8')
writeFileSync(join(docsDir, 'logo.svg'), logoSvg, 'utf-8')
writeFileSync(join(docsDir, 'logo-wordmark.svg'), wordmarkSvg, 'utf-8')
console.log('favicon.svg, docs/assets/logo.svg, docs/assets/logo-wordmark.svg')

const PNG_SIZES = [16, 32, 48, 180, 192, 512]
const ICO_SIZES = [16, 32, 48]
const built = new Map()

for (const size of PNG_SIZES) {
  const pixels =
    size === 180
      ? onBackground(rasterise(size, { scale: 0.78 }), PAPER)
      : rasterise(size)
  const data = encodePng(pixels, size)
  built.set(size, data)
  const name = size === 180 ? 'apple-touch-icon.png' : `icon-${size}.png`
  writeFileSync(join(publicDir, name), data)
  console.log(`${name} (${data.length} B)`)
}

// For the README of a fork, a slide or a course sheet: the mark as a plain image.
writeFileSync(join(docsDir, 'logo-512.png'), built.get(512))

const ico = buildIco(ICO_SIZES.map((size) => ({ size, data: built.get(size) })))
writeFileSync(join(publicDir, 'favicon.ico'), ico)
console.log(`favicon.ico (${ico.length} B, ${ICO_SIZES.join('/')})`)

writeFileSync(
  join(publicDir, 'site.webmanifest'),
  `${JSON.stringify(
    {
      name: 'Interoperabilität GIS — Kursplattform',
      short_name: 'Interop GIS',
      icons: [
        { src: '/icon-192.png', sizes: '192x192', type: 'image/png' },
        { src: '/icon-512.png', sizes: '512x512', type: 'image/png' },
      ],
      theme_color: THEME_COLOUR,
      background_color: '#ffffff',
      display: 'standalone',
      start_url: '/app',
    },
    null,
    2,
  )}\n`,
  'utf-8',
)
console.log('site.webmanifest')
