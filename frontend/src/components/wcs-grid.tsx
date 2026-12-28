import { Group, Stack, Text } from '@mantine/core'
import { useEffect, useRef, useState } from 'react'

import type { CoverageGrid } from '../lib/ogc'

/**
 * The numbers a WCS returned, drawn as a small raster.
 *
 * The point of the component is the one thing a WMS cannot give you: the colour
 * ramp is applied *here*, in the client, over values the service delivered
 * unrendered. Hovering reads the value back out of the array, not out of a
 * picture — there is no picture until this component makes one.
 */
export function WcsGrid({
  grid,
  height = 260,
  valueLabel,
}: {
  grid: CoverageGrid
  height?: number
  valueLabel: (value: string) => string
}) {
  const canvas = useRef<HTMLCanvasElement | null>(null)
  const [hover, setHover] = useState<number | null>(null)

  useEffect(() => {
    const element = canvas.current
    if (!element) return
    const rows = grid.rows.length
    const cols = grid.columns
    element.width = cols
    element.height = rows
    const context = element.getContext('2d')
    if (!context) return

    const image = context.createImageData(cols, rows)
    const span = grid.max - grid.min || 1
    for (let y = 0; y < rows; y += 1) {
      for (let x = 0; x < cols; x += 1) {
        const value = grid.rows[y][x]
        const [r, g, b] = ramp(Number.isFinite(value) ? (value - grid.min) / span : 0)
        const offset = (y * cols + x) * 4
        image.data[offset] = r
        image.data[offset + 1] = g
        image.data[offset + 2] = b
        image.data[offset + 3] = Number.isFinite(value) ? 255 : 0
      }
    }
    context.putImageData(image, 0, 0)
  }, [grid])

  return (
    <Stack gap={4}>
      <canvas
        ref={canvas}
        style={{
          width: '100%',
          height,
          objectFit: 'contain',
          // The grid is 100 × 100 cells: show the cells, do not smooth them away.
          imageRendering: 'pixelated',
          borderRadius: 8,
          background: 'transparent',
        }}
        onMouseLeave={() => setHover(null)}
        onMouseMove={(event) => {
          const rect = event.currentTarget.getBoundingClientRect()
          // The canvas is letter-boxed by object-fit: contain, so the drawn area
          // is not the element area.
          const scale = Math.min(rect.width / grid.columns, rect.height / grid.rows.length)
          const drawnWidth = grid.columns * scale
          const drawnHeight = grid.rows.length * scale
          const x = Math.floor((event.clientX - rect.left - (rect.width - drawnWidth) / 2) / scale)
          const y = Math.floor((event.clientY - rect.top - (rect.height - drawnHeight) / 2) / scale)
          const value = grid.rows[y]?.[x]
          setHover(Number.isFinite(value) ? value : null)
        }}
      />
      <Group justify="space-between" gap="xs">
        <Text size="xs" c="dimmed">
          {grid.min.toFixed(0)}
        </Text>
        <div
          style={{
            flex: 1,
            height: 8,
            borderRadius: 4,
            background: `linear-gradient(to right, ${[0, 0.25, 0.5, 0.75, 1]
              .map((t) => `rgb(${ramp(t).join(',')})`)
              .join(', ')})`,
          }}
        />
        <Text size="xs" c="dimmed">
          {grid.max.toFixed(0)}
        </Text>
      </Group>
      <Text size="xs" c="dimmed" ta="center">
        {hover === null ? ' ' : valueLabel(hover.toFixed(1))}
      </Text>
    </Stack>
  )
}

/** A plain terrain ramp: green lowlands, brown hills, white summits. */
function ramp(t: number): [number, number, number] {
  const stops: [number, [number, number, number]][] = [
    [0, [38, 96, 62]],
    [0.35, [148, 168, 88]],
    [0.6, [186, 150, 96]],
    [0.85, [150, 118, 96]],
    [1, [250, 250, 250]],
  ]
  const clamped = Math.max(0, Math.min(1, t))
  for (let i = 1; i < stops.length; i += 1) {
    const [position, colour] = stops[i]
    if (clamped <= position) {
      const [previousPosition, previousColour] = stops[i - 1]
      const f = (clamped - previousPosition) / (position - previousPosition || 1)
      return [
        Math.round(previousColour[0] + f * (colour[0] - previousColour[0])),
        Math.round(previousColour[1] + f * (colour[1] - previousColour[1])),
        Math.round(previousColour[2] + f * (colour[2] - previousColour[2])),
      ]
    }
  }
  return stops[stops.length - 1][1]
}
