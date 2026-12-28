import { useComputedColorScheme } from '@mantine/core'
import { useEffect, useMemo, useRef, useState } from 'react'

import { formatNumber, niceScale, truncateLabel, type Point } from '../lib/csv'
import { useI18n } from '../state/language-context'

/**
 * A single-series line or bar chart in plain SVG.
 *
 * Hand-drawn rather than pulled from a charting library: one series, one axis,
 * no legend — the whole surface is a few hundred lines, and it inherits the
 * platform's rule that the SPA fetches nothing from a third party.
 *
 * The specs are deliberate, not taste: 2px line, bars capped at 24px with a
 * rounded data-end and a 2px gap of surface between neighbours, hairline solid
 * gridlines one step off the surface, and text in text tokens — never in the
 * series colour. Values are readable three ways (axis, tooltip, and the table
 * on the same page), so no value is gated behind a hover.
 */

// Both modes are chosen, not derived: the dark step is a different blue picked
// for the dark surface, because flipping a light-mode hue into dark either
// glares or sinks into the background.
const COLORS = {
  light: {
    series: '#2a78d6',
    surface: '#ffffff',
    grid: '#e1e0d9',
    axis: '#c3c2b7',
    muted: '#898781',
    text: '#0b0b0b',
  },
  dark: {
    series: '#3987e5',
    // Must be the colour of the card the chart sits on (Mantine's dark-7 body),
    // not merely "a dark grey": the 2px ring around a marker is drawn in it, and
    // a near-miss reads as a halo rather than as separation.
    surface: '#242424',
    grid: '#2c2c2a',
    axis: '#383835',
    muted: '#898781',
    text: '#ffffff',
  },
} as const

const PLOT_HEIGHT = 300
// The container has to include the x-axis band, or the labels get cut off and
// the card grows a nested scrollbar.
const MARGIN = { top: 16, right: 20, bottom: 64, left: 68 }
const MAX_BAR_WIDTH = 24
const BAR_GAP = 2
/** X labels are rotated by this much; the thinning maths below depends on it. */
const LABEL_ANGLE = 35
/** 11px type plus a little air — the clearance two rotated labels need. */
const LABEL_LINE_HEIGHT = 13

type Props = {
  points: Point[]
  type: 'line' | 'bar'
  xLabel: string
  yLabel: string
}

export function SimpleChart({ points, type, xLabel, yLabel }: Props) {
  const { t } = useI18n()
  const scheme = useComputedColorScheme('light')
  const c = COLORS[scheme === 'dark' ? 'dark' : 'light']

  const wrapRef = useRef<HTMLDivElement>(null)
  const [width, setWidth] = useState(720)
  const [hover, setHover] = useState<number | null>(null)

  // Width comes from the element rather than a fixed viewBox, so the text stays
  // at its intended size instead of being scaled with the drawing.
  useEffect(() => {
    const node = wrapRef.current
    if (!node) return
    const observer = new ResizeObserver(([entry]) => {
      setWidth(Math.max(320, entry.contentRect.width))
    })
    observer.observe(node)
    return () => observer.disconnect()
  }, [])

  const height = PLOT_HEIGHT + MARGIN.top + MARGIN.bottom
  const plotW = Math.max(10, width - MARGIN.left - MARGIN.right)
  const plotH = PLOT_HEIGHT

  const scale = useMemo(() => {
    const values = points.map((p) => p.value)
    const dataMin = values.length ? Math.min(...values) : 0
    const dataMax = values.length ? Math.max(...values) : 1
    // Bars are read as areas from zero, so their axis must include zero. A line
    // is read as a shape, so it may be zoomed to its own range.
    const lo = type === 'bar' ? Math.min(0, dataMin) : dataMin
    const hi = type === 'bar' ? Math.max(0, dataMax) : dataMax
    return niceScale(lo, hi)
  }, [points, type])

  const y = (value: number) =>
    MARGIN.top + plotH - ((value - scale.min) / (scale.max - scale.min || 1)) * plotH

  const band = points.length > 0 ? plotW / points.length : plotW
  const x = (index: number) =>
    type === 'bar'
      ? MARGIN.left + band * index + band / 2
      : MARGIN.left + (points.length <= 1 ? plotW / 2 : (plotW * index) / (points.length - 1))

  // Thin the x labels until they stop colliding.
  //
  // The labels are rotated, so their *length* is irrelevant: parallel lines of
  // text collide on their perpendicular distance, not their horizontal one. Two
  // neighbours a horizontal step `s` apart sit `s · sin(angle)` apart across the
  // text, so the step only has to clear the line height. Sizing this by text
  // width instead — the obvious-looking mistake — drops every second category
  // label on a ten-bar chart, where there was room for all ten.
  const labelEvery = useMemo(() => {
    if (points.length === 0) return 1
    const minStep = LABEL_LINE_HEIGHT / Math.sin((LABEL_ANGLE * Math.PI) / 180)
    return Math.max(1, Math.ceil(minStep / Math.max(1, plotW / points.length)))
  }, [points, plotW])

  if (points.length === 0) {
    return (
      <div ref={wrapRef} style={{ padding: 24, color: c.muted, fontSize: 14 }}>
        {t.chart.empty}
      </div>
    )
  }

  const baselineY = y(Math.max(scale.min, Math.min(0, scale.max)))
  const barWidth = Math.min(MAX_BAR_WIDTH, Math.max(1, band - BAR_GAP))
  const showMarkers = type === 'line' && points.length <= 60

  const hovered = hover !== null ? points[hover] : null

  return (
    <div ref={wrapRef} style={{ position: 'relative', width: '100%' }}>
      <svg
        width={width}
        height={height}
        role="img"
        aria-label={t.chart.aria(type, yLabel, xLabel)}
        style={{ display: 'block', overflow: 'visible' }}
        onMouseLeave={() => setHover(null)}
        onMouseMove={(event) => {
          const box = event.currentTarget.getBoundingClientRect()
          const px = event.clientX - box.left - MARGIN.left
          if (px < -MARGIN.left / 2 || px > plotW + MARGIN.right) return setHover(null)
          const index =
            type === 'bar'
              ? Math.floor(px / band)
              : Math.round((px / plotW) * (points.length - 1))
          setHover(index >= 0 && index < points.length ? index : null)
        }}
      >
        {/* Gridlines and ticks: hairline, solid, one step off the surface. */}
        {scale.ticks.map((tick) => (
          <g key={tick}>
            <line
              x1={MARGIN.left}
              x2={MARGIN.left + plotW}
              y1={y(tick)}
              y2={y(tick)}
              stroke={tick === 0 ? c.axis : c.grid}
              strokeWidth={1}
            />
            <text
              x={MARGIN.left - 10}
              y={y(tick)}
              textAnchor="end"
              dominantBaseline="middle"
              fontSize={11}
              fill={c.muted}
              style={{ fontVariantNumeric: 'tabular-nums' }}
            >
              {formatNumber(tick)}
            </text>
          </g>
        ))}

        {/* Crosshair sits under the marks so it never covers them. */}
        {hover !== null && (
          <line
            x1={x(hover)}
            x2={x(hover)}
            y1={MARGIN.top}
            y2={MARGIN.top + plotH}
            stroke={c.axis}
            strokeWidth={1}
          />
        )}

        {type === 'bar'
          ? points.map((point, i) => {
              const top = Math.min(y(point.value), baselineY)
              const barH = Math.abs(baselineY - y(point.value))
              const r = Math.min(4, barWidth / 2, barH)
              const left = x(i) - barWidth / 2
              const up = point.value >= 0
              // Rounded at the data end, square at the baseline — the corner
              // radius marks where the value is, not where the axis is.
              const d = up
                ? `M${left},${top + barH} L${left},${top + r} Q${left},${top} ${left + r},${top} ` +
                  `L${left + barWidth - r},${top} Q${left + barWidth},${top} ${left + barWidth},${top + r} ` +
                  `L${left + barWidth},${top + barH} Z`
                : `M${left},${top} L${left},${top + barH - r} Q${left},${top + barH} ${left + r},${top + barH} ` +
                  `L${left + barWidth - r},${top + barH} Q${left + barWidth},${top + barH} ${left + barWidth},${top + barH - r} ` +
                  `L${left + barWidth},${top} Z`
              return (
                <path
                  key={i}
                  d={d}
                  fill={c.series}
                  opacity={hover === null || hover === i ? 1 : 0.55}
                />
              )
            })
          : (
            <>
              <polyline
                points={points.map((p, i) => `${x(i)},${y(p.value)}`).join(' ')}
                fill="none"
                stroke={c.series}
                strokeWidth={2}
                strokeLinejoin="round"
                strokeLinecap="round"
              />
              {showMarkers &&
                points.map((p, i) => (
                  // 2px surface ring keeps a marker legible where it crosses
                  // the line or a neighbour.
                  <circle
                    key={i}
                    cx={x(i)}
                    cy={y(p.value)}
                    r={4}
                    fill={c.series}
                    stroke={c.surface}
                    strokeWidth={2}
                  />
                ))}
              {hover !== null && !showMarkers && (
                <circle
                  cx={x(hover)}
                  cy={y(points[hover].value)}
                  r={4}
                  fill={c.series}
                  stroke={c.surface}
                  strokeWidth={2}
                />
              )}
            </>
          )}

        {/* Baseline last, so marks sit on it rather than under it. */}
        <line
          x1={MARGIN.left}
          x2={MARGIN.left + plotW}
          y1={baselineY}
          y2={baselineY}
          stroke={c.axis}
          strokeWidth={1}
        />

        {points.map((point, i) =>
          i % labelEvery === 0 ? (
            <text
              key={i}
              x={x(i)}
              y={MARGIN.top + plotH + 16}
              fontSize={11}
              fill={c.muted}
              textAnchor="end"
              transform={`rotate(-35 ${x(i)} ${MARGIN.top + plotH + 16})`}
            >
              {truncateLabel(point.label)}
            </text>
          ) : null,
        )}

        <text
          x={MARGIN.left + plotW / 2}
          y={height - 6}
          fontSize={11}
          fill={c.muted}
          textAnchor="middle"
        >
          {xLabel}
        </text>
        <text
          x={14}
          y={MARGIN.top + plotH / 2}
          fontSize={11}
          fill={c.muted}
          textAnchor="middle"
          transform={`rotate(-90 14 ${MARGIN.top + plotH / 2})`}
        >
          {yLabel}
        </text>
      </svg>

      {hovered && (
        <div
          style={{
            position: 'absolute',
            // Flip to the left of the cursor near the right edge so the tooltip
            // never pushes the card wider.
            left: Math.min(x(hover!) + 12, width - 180),
            top: Math.max(0, y(hovered.value) - 12),
            pointerEvents: 'none',
            background: c.surface,
            color: c.text,
            border: `1px solid ${c.axis}`,
            borderRadius: 6,
            padding: '6px 10px',
            fontSize: 12,
            boxShadow: '0 2px 8px rgba(0,0,0,0.12)',
            maxWidth: 220,
          }}
        >
          <div style={{ color: c.muted }}>{hovered.label || t.chart.emptyLabel}</div>
          <div style={{ fontWeight: 600, fontVariantNumeric: 'tabular-nums' }}>
            {formatNumber(hovered.value)}
          </div>
        </div>
      )}
    </div>
  )
}
