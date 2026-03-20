import type { Position } from 'geojson'
import { clampNumber } from './colorScale'

const REF_LATITUDE = 31.3167
const REF_LAT_RAD = (REF_LATITUDE * Math.PI) / 180
const METER_PER_DEGREE_LON = 111320 * Math.cos(REF_LAT_RAD)
const METER_PER_DEGREE_LAT = 110540

const toProjectedPoint = (coordinate: Position): [number, number] => [
  coordinate[0] * METER_PER_DEGREE_LON,
  coordinate[1] * METER_PER_DEGREE_LAT,
]

const pointToSegmentDistance = (
  point: [number, number],
  segmentStart: [number, number],
  segmentEnd: [number, number],
): number => {
  const [px, py] = point
  const [sx, sy] = segmentStart
  const [ex, ey] = segmentEnd
  const segmentDx = ex - sx
  const segmentDy = ey - sy
  const lengthSquared = segmentDx * segmentDx + segmentDy * segmentDy

  if (lengthSquared === 0) {
    return Math.hypot(px - sx, py - sy)
  }

  const projection =
    ((px - sx) * segmentDx + (py - sy) * segmentDy) / lengthSquared
  const t = clampNumber(projection, 0, 1)
  const projectedX = sx + t * segmentDx
  const projectedY = sy + t * segmentDy

  return Math.hypot(px - projectedX, py - projectedY)
}

export const getLineLengthMeters = (coordinates: Position[]): number => {
  let total = 0

  for (let i = 1; i < coordinates.length; i += 1) {
    const [startX, startY] = toProjectedPoint(coordinates[i - 1])
    const [endX, endY] = toProjectedPoint(coordinates[i])
    total += Math.hypot(endX - startX, endY - startY)
  }

  return total
}

export const getLineCenter = (
  coordinates: Position[],
  fallback: [number, number],
): [number, number] => {
  if (coordinates.length === 0) {
    return fallback
  }

  const [sumLon, sumLat] = coordinates.reduce(
    (acc, coordinate) => [acc[0] + coordinate[0], acc[1] + coordinate[1]],
    [0, 0],
  )

  return [sumLon / coordinates.length, sumLat / coordinates.length]
}

export const getPointToLineDistance = (
  pointCoordinate: Position,
  lineCoordinates: Position[],
): number => {
  if (lineCoordinates.length <= 1) {
    return Number.POSITIVE_INFINITY
  }

  const projectedPoint = toProjectedPoint(pointCoordinate)
  let minDistance = Number.POSITIVE_INFINITY

  for (let i = 1; i < lineCoordinates.length; i += 1) {
    const projectedStart = toProjectedPoint(lineCoordinates[i - 1])
    const projectedEnd = toProjectedPoint(lineCoordinates[i])
    const distance = pointToSegmentDistance(
      projectedPoint,
      projectedStart,
      projectedEnd,
    )

    if (distance < minDistance) {
      minDistance = distance
    }
  }

  return minDistance
}
