const COLD_COLOR: [number, number, number] = [91, 137, 166]
const MID_COLOR: [number, number, number] = [122, 126, 132]
const HOT_COLOR: [number, number, number] = [200, 60, 35]

const clamp = (value: number, min: number, max: number) =>
  Math.min(max, Math.max(min, value))

const lerp = (start: number, end: number, t: number) =>
  Math.round(start + (end - start) * t)

const lerpColor = (
  from: [number, number, number],
  to: [number, number, number],
  t: number,
): [number, number, number] => [
  lerp(from[0], to[0], t),
  lerp(from[1], to[1], t),
  lerp(from[2], to[2], t),
]

export const getRoadHeatColor = (
  integration: number,
): [number, number, number, number] => {
  const value = clamp(integration, 0, 1)

  if (value <= 0.5) {
    const t = value / 0.5
    const rgb = lerpColor(COLD_COLOR, MID_COLOR, t)
    return [rgb[0], rgb[1], rgb[2], 228]
  }

  const t = (value - 0.5) / 0.5
  const rgb = lerpColor(MID_COLOR, HOT_COLOR, t)
  return [rgb[0], rgb[1], rgb[2], 235]
}

export const clampNumber = clamp
