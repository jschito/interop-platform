import mermaid from 'mermaid'

/**
 * Exporting a mermaid diagram as SVG, PNG or PDF — for exercise sheets and slides.
 *
 * The diagram is rendered once more for the export, not copied from the page:
 * - always in the light theme, so a reader in dark mode does not get a dark figure;
 * - with labels as SVG text instead of HTML (`htmlLabels: false`). HTML labels sit
 *   in <foreignObject>, and a canvas that has drawn one is "tainted": the browser
 *   then refuses to hand out its pixels, and PNG export fails. svg2pdf cannot draw
 *   them either.
 * Same `securityLevel: 'strict'` as on the page. The PDF libraries are loaded on
 * demand, so they cost nothing until someone asks for a PDF.
 */

export type ExportFormat = 'svg' | 'png' | 'pdf'

/** mermaid's global configuration for drawing on the page (the export changes it briefly). */
export function initializeForDisplay(scheme: 'light' | 'dark'): void {
  mermaid.initialize({
    startOnLoad: false,
    securityLevel: 'strict',
    theme: scheme === 'dark' ? 'dark' : 'default',
  })
}

type Rendered = { svg: SVGSVGElement; width: number; height: number; text: string }

const PNG_SCALE = 3 // ~300 dpi at the diagram's natural size: sharp enough for print

async function renderForExport(code: string, restore: () => void): Promise<Rendered> {
  mermaid.initialize({
    startOnLoad: false,
    securityLevel: 'strict',
    theme: 'default',
    htmlLabels: false,
    flowchart: { htmlLabels: false },
    class: { htmlLabels: false },
  })
  let markup: string
  try {
    markup = (await mermaid.render(`x${Math.random().toString(36).slice(2)}`, code)).svg
  } finally {
    restore()
  }
  const svg = new DOMParser().parseFromString(markup, 'image/svg+xml').documentElement as unknown as SVGSVGElement
  const box = svg.viewBox.baseVal
  const width = Math.ceil(box?.width || 800)
  const height = Math.ceil(box?.height || 600)
  // mermaid sizes the SVG to its container (width="100%", max-width in style);
  // a file on its own needs its real size.
  svg.setAttribute('width', String(width))
  svg.setAttribute('height', String(height))
  svg.removeAttribute('style')
  svg.setAttribute('xmlns', 'http://www.w3.org/2000/svg')
  // A white sheet behind the figure: transparent backgrounds turn black in some viewers.
  const background = document.createElementNS('http://www.w3.org/2000/svg', 'rect')
  background.setAttribute('x', String(box?.x ?? 0))
  background.setAttribute('y', String(box?.y ?? 0))
  background.setAttribute('width', String(width))
  background.setAttribute('height', String(height))
  background.setAttribute('fill', '#ffffff')
  svg.insertBefore(background, svg.firstChild)
  return { svg, width, height, text: new XMLSerializer().serializeToString(svg) }
}

function save(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

async function toPng(rendered: Rendered): Promise<Blob> {
  const url = URL.createObjectURL(new Blob([rendered.text], { type: 'image/svg+xml' }))
  try {
    const image = new Image()
    image.decoding = 'async'
    image.src = url
    await image.decode()
    const canvas = document.createElement('canvas')
    canvas.width = rendered.width * PNG_SCALE
    canvas.height = rendered.height * PNG_SCALE
    const context = canvas.getContext('2d')
    if (!context) throw new Error('No 2D canvas')
    context.fillStyle = '#ffffff'
    context.fillRect(0, 0, canvas.width, canvas.height)
    context.drawImage(image, 0, 0, canvas.width, canvas.height)
    return await new Promise<Blob>((resolve, reject) =>
      canvas.toBlob((blob) => (blob ? resolve(blob) : reject(new Error('PNG encoding failed'))), 'image/png'),
    )
  } finally {
    URL.revokeObjectURL(url)
  }
}

async function toPdf(rendered: Rendered): Promise<Blob> {
  const [{ jsPDF }] = await Promise.all([import('jspdf'), import('svg2pdf.js')])
  const { width, height } = rendered
  const pdf = new jsPDF({ orientation: width > height ? 'l' : 'p', unit: 'pt', format: [width, height] })
  // svg2pdf reads computed styles, so the SVG has to be in the document while it works.
  const host = document.createElement('div')
  host.style.cssText = 'position:fixed;left:-100000px;top:0;'
  host.appendChild(rendered.svg)
  document.body.appendChild(host)
  try {
    await pdf.svg(rendered.svg, { x: 0, y: 0, width, height })
  } finally {
    host.remove()
  }
  return pdf.output('blob')
}

/**
 * Renders `code` and saves it as `<basename>.<format>`. `restore` puts mermaid's
 * global configuration back the way the page's own renderer expects it.
 */
export async function exportDiagram(
  code: string,
  format: ExportFormat,
  basename: string,
  restore: () => void,
): Promise<void> {
  const rendered = await renderForExport(code, restore)
  const name = `${basename}.${format}`
  if (format === 'svg') save(new Blob([rendered.text], { type: 'image/svg+xml' }), name)
  else if (format === 'png') save(await toPng(rendered), name)
  else save(await toPdf(rendered), name)
}
