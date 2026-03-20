import type {
  Feature,
  FeatureCollection,
  LineString,
  Point,
  Polygon,
  Position,
} from 'geojson'

export type WaterwayProperties = {
  name: string
  channel: 'primary' | 'branch'
}

export type RoadProperties = {
  id: string
  name: string
  integration: number
}

export type BuildingProperties = {
  id: string
  name: string
  type: 'shop' | 'house' | 'bridge'
}

export type WaterwaysGeoJson = FeatureCollection<Polygon, WaterwayProperties>
export type RoadsGeoJson = FeatureCollection<LineString, RoadProperties>
export type BuildingsGeoJson = FeatureCollection<Point, BuildingProperties>

export type RoadMetric = {
  id: string
  name: string
  integration: number
  shopCount: number
  shopDensity: number
  center: [number, number]
  coordinates: Position[]
}

export type SelectedRoad = {
  id: string
  name: string
  integration: number
  longitude: number
  latitude: number
}

export type ChartDatum = {
  value: [number, number]
  roadId: string
  roadName: string
  integration: number
  shopDensity: number
  shopCount: number
  symbolSize?: number
  itemStyle?: {
    color: string
    borderColor: string
    borderWidth: number
    shadowColor: string
    shadowBlur: number
  }
}

export type AnyRoadFeature = Feature<LineString, RoadProperties>
export type AnyBuildingFeature = Feature<Point, BuildingProperties>

export const EMPTY_WATERWAYS: WaterwaysGeoJson = {
  type: 'FeatureCollection',
  features: [],
}

export const EMPTY_ROADS: RoadsGeoJson = {
  type: 'FeatureCollection',
  features: [],
}

export const EMPTY_BUILDINGS: BuildingsGeoJson = {
  type: 'FeatureCollection',
  features: [],
}

export const isRoadFeature = (
  feature: unknown,
): feature is AnyRoadFeature => {
  if (!feature || typeof feature !== 'object') {
    return false
  }

  const candidate = feature as AnyRoadFeature
  return (
    candidate.geometry?.type === 'LineString' &&
    typeof candidate.properties?.id === 'string' &&
    typeof candidate.properties?.integration === 'number'
  )
}

export const isBuildingFeature = (
  feature: unknown,
): feature is AnyBuildingFeature => {
  if (!feature || typeof feature !== 'object') {
    return false
  }

  const candidate = feature as AnyBuildingFeature
  return (
    candidate.geometry?.type === 'Point' &&
    typeof candidate.properties?.id === 'string' &&
    typeof candidate.properties?.type === 'string'
  )
}

export const toSelectedRoad = (road: RoadMetric): SelectedRoad => ({
  id: road.id,
  name: road.name,
  integration: road.integration,
  longitude: road.center[0],
  latitude: road.center[1],
})
