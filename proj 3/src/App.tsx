import { lazy, Suspense, useEffect, useMemo, useState } from 'react'
import DeckGL from '@deck.gl/react'
import { GeoJsonLayer } from '@deck.gl/layers'
import type { Layer, PickingInfo } from '@deck.gl/core'
import MapView, { Popup } from 'react-map-gl/maplibre'
import maplibregl from 'maplibre-gl'
import type { Feature, LineString, Point } from 'geojson'
import {
  BookOpen,
  Building2,
  Image as ImageIcon,
  LineChart,
  Network,
  Waves,
} from 'lucide-react'
import 'maplibre-gl/dist/maplibre-gl.css'
import {
  EMPTY_BUILDINGS,
  EMPTY_ROADS,
  EMPTY_WATERWAYS,
  isBuildingFeature,
  isRoadFeature,
  toSelectedRoad,
  type BuildingProperties,
  type BuildingsGeoJson,
  type RoadMetric,
  type RoadProperties,
  type RoadsGeoJson,
  type SelectedRoad,
  type WaterwaysGeoJson,
} from './types/geo'
import { clampNumber, getRoadHeatColor } from './utils/colorScale'
import {
  getLineCenter,
  getLineLengthMeters,
  getPointToLineDistance,
} from './utils/geoMath'

const SyntaxScatterChart = lazy(() => import('./components/SyntaxScatterChart'))

type NarrativeStage = 'macro' | 'meso' | 'micro'

const INITIAL_VIEW_STATE = {
  longitude: 120.6438,
  latitude: 31.3167,
  zoom: 14.5,
  minZoom: 12,
  maxZoom: 18,
  pitch: 0,
  bearing: 0,
}

const BASEMAP_STYLE =
  'https://basemaps.cartocdn.com/gl/positron-nolabels-gl-style/style.json'

type ViewState = {
  longitude: number
  latitude: number
  zoom: number
  minZoom: number
  maxZoom: number
  pitch: number
  bearing: number
}

function App() {
  const [stage, setStage] = useState<NarrativeStage>('macro')
  const [waterways, setWaterways] = useState<WaterwaysGeoJson | null>(null)
  const [roads, setRoads] = useState<RoadsGeoJson | null>(null)
  const [buildings, setBuildings] = useState<BuildingsGeoJson | null>(null)
  const [fadeProgress, setFadeProgress] = useState(0)
  const [hoveredRoadId, setHoveredRoadId] = useState<string | null>(null)
  const [chartHoveredRoadId, setChartHoveredRoadId] = useState<string | null>(null)
  const [selectedRoad, setSelectedRoad] = useState<SelectedRoad | null>(null)
  const [viewState, setViewState] = useState<ViewState>(INITIAL_VIEW_STATE)

  useEffect(() => {
    let mounted = true

    const loadData = async () => {
      try {
        const [waterwaysResponse, roadsResponse, buildingsResponse] = await Promise.all([
          fetch('/mock/waterways.json'),
          fetch('/mock/roads.json'),
          fetch('/mock/buildings.json'),
        ])

        const [waterwaysJson, roadsJson, buildingsJson] = await Promise.all([
          waterwaysResponse.json(),
          roadsResponse.json(),
          buildingsResponse.json(),
        ])

        if (!mounted) {
          return
        }

        setWaterways(waterwaysJson as WaterwaysGeoJson)
        setRoads(roadsJson as RoadsGeoJson)
        setBuildings(buildingsJson as BuildingsGeoJson)
      } catch (error) {
        console.error('Failed to load mock geojson:', error)
      }
    }

    loadData()

    return () => {
      mounted = false
    }
  }, [])

  useEffect(() => {
    if (!waterways || !roads) {
      return
    }

    let frameId = 0
    const durationMs = 1200
    const start = performance.now()

    const animate = (timestamp: number) => {
      const progress = Math.min((timestamp - start) / durationMs, 1)
      setFadeProgress(progress)

      if (progress < 1) {
        frameId = requestAnimationFrame(animate)
      }
    }

    setFadeProgress(0)
    frameId = requestAnimationFrame(animate)

    return () => {
      cancelAnimationFrame(frameId)
    }
  }, [waterways, roads])

  useEffect(() => {
    if (stage === 'macro') {
      setHoveredRoadId(null)
      setChartHoveredRoadId(null)
      setSelectedRoad(null)
    }
  }, [stage])

  const roadMetrics = useMemo(() => {
    const sourceRoads = roads ?? EMPTY_ROADS
    const sourceBuildings = buildings ?? EMPTY_BUILDINGS

    const metrics: RoadMetric[] = sourceRoads.features
      .filter(isRoadFeature)
      .map((feature) => {
        const coordinates = feature.geometry.coordinates

        return {
          id: feature.properties.id,
          name: feature.properties.name,
          integration: feature.properties.integration,
          shopCount: 0,
          shopDensity: 0,
          center: getLineCenter(coordinates, [
            INITIAL_VIEW_STATE.longitude,
            INITIAL_VIEW_STATE.latitude,
          ]),
          coordinates,
        }
      })

    const shopPoints = sourceBuildings.features.filter(
      (feature) =>
        isBuildingFeature(feature) && feature.properties.type === 'shop',
    )

    for (const shop of shopPoints) {
      let nearestRoad: RoadMetric | null = null
      let nearestDistance = Number.POSITIVE_INFINITY

      for (const road of metrics) {
        const distance = getPointToLineDistance(
          shop.geometry.coordinates,
          road.coordinates,
        )

        if (distance < nearestDistance) {
          nearestDistance = distance
          nearestRoad = road
        }
      }

      if (nearestRoad) {
        nearestRoad.shopCount += 1
      }
    }

    return metrics.map((road) => {
      const length = getLineLengthMeters(road.coordinates)
      const density = length > 0 ? road.shopCount / (length / 100) : 0

      return {
        ...road,
        shopDensity: Number(density.toFixed(2)),
      }
    })
  }, [roads, buildings])

  const activeRoadId = chartHoveredRoadId ?? hoveredRoadId ?? selectedRoad?.id ?? null

  const activeMetric = useMemo(
    () => roadMetrics.find((road) => road.id === activeRoadId) ?? null,
    [roadMetrics, activeRoadId],
  )

  const selectedMetric = useMemo(
    () => roadMetrics.find((road) => road.id === selectedRoad?.id) ?? null,
    [roadMetrics, selectedRoad],
  )

  const shopCount = useMemo(
    () =>
      (buildings ?? EMPTY_BUILDINGS).features.filter(
        (feature) =>
          isBuildingFeature(feature) && feature.properties.type === 'shop',
      ).length,
    [buildings],
  )

  const handleHover = (info: PickingInfo) => {
    if (stage === 'macro') {
      setHoveredRoadId(null)
      return
    }

    if (info.layer?.id !== 'roads-heat' || !isRoadFeature(info.object)) {
      setHoveredRoadId(null)
      return
    }

    setHoveredRoadId(info.object.properties.id)
  }

  const handleClick = (info: PickingInfo) => {
    if (stage === 'macro') {
      return
    }

    if (info.layer?.id !== 'roads-heat' || !isRoadFeature(info.object) || !info.coordinate) {
      setSelectedRoad(null)
      return
    }

    const { id, name, integration } = info.object.properties

    setSelectedRoad({
      id,
      name,
      integration,
      longitude: info.coordinate[0],
      latitude: info.coordinate[1],
    })
  }

  const layers = useMemo(() => {
    const roadSource = roads ?? EMPTY_ROADS

    const renderLayers: Layer[] = [
      new GeoJsonLayer({
        id: 'waterways-fill',
        data: waterways ?? EMPTY_WATERWAYS,
        pickable: false,
        filled: true,
        stroked: false,
        opacity: fadeProgress,
        getFillColor: [91, 137, 166, 150],
      }),
      new GeoJsonLayer({
        id: 'roads-base',
        data: roadSource,
        pickable: false,
        stroked: true,
        filled: false,
        opacity: fadeProgress,
        getLineColor: stage === 'macro' ? [74, 90, 106, 214] : [74, 90, 106, 95],
        getLineWidth: 2,
        lineWidthMinPixels: 1.2,
      }),
    ]

    if (stage !== 'macro') {
      renderLayers.push(
        new GeoJsonLayer({
          id: 'roads-heat',
          data: roadSource,
          pickable: true,
          autoHighlight: false,
          filled: false,
          stroked: true,
          opacity: fadeProgress,
          lineWidthUnits: 'pixels',
          getLineColor: (feature) => {
            const road = (feature as Feature<LineString, RoadProperties>).properties

            if (chartHoveredRoadId === road.id || hoveredRoadId === road.id) {
              return [26, 26, 26, 255]
            }

            if (selectedRoad?.id === road.id) {
              return [200, 60, 35, 255]
            }

            return getRoadHeatColor(road.integration)
          },
          getLineWidth: (feature) => {
            const road = (feature as Feature<LineString, RoadProperties>).properties

            if (chartHoveredRoadId === road.id || selectedRoad?.id === road.id) {
              return 5
            }

            if (hoveredRoadId === road.id) {
              return 4
            }

            return 2 + road.integration * 2
          },
          lineWidthMinPixels: 1.5,
        }),
      )
    }

    if (stage === 'micro') {
      renderLayers.push(
        new GeoJsonLayer({
          id: 'buildings-points',
          data: buildings ?? EMPTY_BUILDINGS,
          pickable: false,
          pointType: 'circle',
          filled: true,
          stroked: true,
          opacity: 0.92,
          getPointRadius: 4,
          pointRadiusMinPixels: 3,
          pointRadiusMaxPixels: 7,
          getFillColor: (feature) => {
            const building = (feature as Feature<Point, BuildingProperties>)
              .properties

            if (building.type === 'shop') {
              return [200, 60, 35, 220]
            }

            if (building.type === 'bridge') {
              return [74, 90, 106, 220]
            }

            return [51, 51, 51, 188]
          },
          getLineColor: [245, 245, 245, 255],
          lineWidthMinPixels: 1,
        }),
      )
    }

    return renderLayers
  }, [
    waterways,
    roads,
    buildings,
    fadeProgress,
    stage,
    hoveredRoadId,
    chartHoveredRoadId,
    selectedRoad,
  ])

  const canZoomIn = viewState.zoom < viewState.maxZoom - 0.01
  const canZoomOut = viewState.zoom > viewState.minZoom + 0.01

  const adjustZoom = (step: number) => {
    setViewState((prev) => ({
      ...prev,
      zoom: clampNumber(prev.zoom + step, prev.minZoom, prev.maxZoom),
      pitch: 0,
      bearing: 0,
    }))
  }

  return (
    <main className="relative h-screen w-screen overflow-hidden bg-ink-paper text-ink-black">
      <div className="absolute inset-0">
        <DeckGL
          layers={layers}
          viewState={viewState}
          onViewStateChange={({ viewState: nextViewState }) => {
            if (
              !('longitude' in nextViewState) ||
              !('latitude' in nextViewState) ||
              !('zoom' in nextViewState)
            ) {
              return
            }

            setViewState((prev) => ({
              ...prev,
              longitude: nextViewState.longitude,
              latitude: nextViewState.latitude,
              zoom: clampNumber(nextViewState.zoom, prev.minZoom, prev.maxZoom),
              pitch: 0,
              bearing: 0,
            }))
          }}
          onHover={handleHover}
          onClick={handleClick}
          getCursor={({ isHovering }) =>
            stage === 'macro' ? 'grab' : isHovering ? 'pointer' : 'grab'
          }
          controller={{
            dragRotate: false,
            touchRotate: false,
            keyboard: true,
            doubleClickZoom: true,
          }}
        >
          <MapView
            mapLib={maplibregl}
            mapStyle={BASEMAP_STYLE}
            attributionControl={false}
            dragRotate={false}
            pitchWithRotate={false}
            touchZoomRotate={false}
            maxPitch={0}
            minPitch={0}
          >
            {stage !== 'macro' && selectedRoad ? (
              <Popup
                longitude={selectedRoad.longitude}
                latitude={selectedRoad.latitude}
                closeButton={true}
                closeOnClick={false}
                offset={14}
                onClose={() => setSelectedRoad(null)}
                className="ink-tooltip"
              >
                <div className="min-w-[180px] space-y-2 text-ink-deep">
                  <p className="border-b border-ink-deep/15 pb-1 text-sm text-ink-black">
                    {selectedRoad.name}
                  </p>
                  <p className="text-xs tracking-[0.08em] text-ink-tile">空间句法整合度</p>
                  <p className="text-lg leading-none text-ink-cinnabar">
                    {selectedRoad.integration.toFixed(2)}
                  </p>
                  <p className="text-xs text-ink-deep/80">
                    商铺密度 {selectedMetric?.shopDensity.toFixed(2) ?? '0.00'} / 100m
                  </p>
                </div>
              </Popup>
            ) : null}
          </MapView>
        </DeckGL>
        <div className="pointer-events-none absolute inset-0 opacity-25">
          <div className="h-full w-full bg-[linear-gradient(transparent_95%,rgba(26,26,26,0.09)_100%),linear-gradient(90deg,transparent_95%,rgba(26,26,26,0.09)_100%)] bg-[size:42px_42px]" />
        </div>
        <div className="pointer-events-none absolute inset-0 bg-gradient-to-b from-ink-paper/20 via-transparent to-ink-paper/28" />
      </div>

      <section className="absolute left-0 top-0 z-20 flex h-full w-full max-w-[460px] flex-col overflow-y-auto border-r border-ink-tile/25 bg-ink-paper/75 p-6 shadow-panel backdrop-blur-md md:w-[25%] md:min-w-[360px]">
        <header className="space-y-4 border-b border-ink-deep/10 pb-5">
          <p className="flex items-center gap-2 text-xs tracking-[0.24em] text-ink-tile">
            <BookOpen className="h-3.5 w-3.5" />
            中国古代建筑成就信息可视化
          </p>
          <h1 className="text-2xl leading-snug text-ink-black">水陆并行的肌理：江南古镇的空间句法与路网结构</h1>
          <p className="text-sm leading-7 text-ink-deep/80">
            以古镇河街关系为核心，观察水系与街巷的空间耦合，建立从宏观格局到微观生活的叙事性可视化表达。
          </p>
        </header>

        <section className="mt-6 space-y-3">
          <p className="text-xs tracking-[0.2em] text-ink-tile">叙事阶段</p>
          <div className="space-y-2 text-sm">
            <button
              onClick={() => setStage('macro')}
              className={`w-full rounded-md border px-4 py-3 text-left ${
                stage === 'macro'
                  ? 'border-ink-cinnabar/35 bg-ink-cinnabar/10 text-ink-cinnabar'
                  : 'border-ink-deep/15 bg-ink-paper/85 text-ink-deep/80'
              }`}
            >
              01 宏观水陆
            </button>
            <button
              onClick={() => setStage('meso')}
              className={`w-full rounded-md border px-4 py-3 text-left ${
                stage === 'meso'
                  ? 'border-ink-cinnabar/35 bg-ink-cinnabar/10 text-ink-cinnabar'
                  : 'border-ink-deep/15 bg-ink-paper/85 text-ink-deep/80'
              }`}
            >
              02 中观句法
            </button>
            <button
              onClick={() => setStage('micro')}
              className={`w-full rounded-md border px-4 py-3 text-left ${
                stage === 'micro'
                  ? 'border-ink-cinnabar/35 bg-ink-cinnabar/10 text-ink-cinnabar'
                  : 'border-ink-deep/15 bg-ink-paper/85 text-ink-deep/80'
              }`}
            >
              03 微观肌理
            </button>
          </div>
        </section>

        {stage === 'macro' ? (
          <section key="macro-panel" className="ink-stage-transition mt-6 space-y-3">
            <p className="flex items-center gap-2 text-xs tracking-[0.2em] text-ink-tile">
              <Waves className="h-3.5 w-3.5" />
              宏观底色说明
            </p>
            <div className="rounded-lg border border-ink-deep/15 bg-white/65 p-4 text-sm leading-7 text-ink-deep/80">
              当前展示河网与基础路网叠置关系，强调“依水成街”的总体格局。
              进入中观阶段后将激活空间句法整合度热力与统计联动。
            </div>
          </section>
        ) : (
          <section key="meso-panel" className="ink-stage-transition mt-6 space-y-3">
            <p className="flex items-center gap-2 text-xs tracking-[0.2em] text-ink-tile">
              <LineChart className="h-3.5 w-3.5" />
              统计联动图谱
            </p>
            <div className="rounded-lg border border-ink-deep/15 bg-white/65 p-3">
              <Suspense
                fallback={
                  <div className="flex h-[280px] items-center justify-center rounded border border-dashed border-ink-deep/20 text-sm text-ink-deep/55">
                    图表组件加载中...
                  </div>
                }
              >
                <SyntaxScatterChart
                  roadMetrics={roadMetrics}
                  activeRoadId={activeRoadId}
                  onHoverRoad={setChartHoveredRoadId}
                  onSelectRoad={(roadId) => {
                    const matchedRoad = roadMetrics.find((road) => road.id === roadId)

                    if (matchedRoad) {
                      setSelectedRoad(toSelectedRoad(matchedRoad))
                    }
                  }}
                />
              </Suspense>
              <p className="mt-2 text-xs text-ink-deep/75">
                当前关注：
                {activeMetric
                  ? `${activeMetric.name} | 整合度 ${activeMetric.integration.toFixed(2)} | 商铺数 ${activeMetric.shopCount}`
                  : '请在图表或道路上悬浮/点击查看联动'}
              </p>
            </div>
          </section>
        )}

        {stage === 'micro' ? (
          <section key="micro-panel" className="ink-stage-transition mt-4 space-y-3 border-t border-ink-deep/10 pt-4">
            <p className="flex items-center gap-2 text-xs tracking-[0.2em] text-ink-tile">
              <ImageIcon className="h-3.5 w-3.5" />
              微观肌理：沿河民居剖面
            </p>
            <article className="space-y-2 rounded-md border border-ink-deep/15 bg-white/55 p-3">
              <img
                src="/mock/section-riverside-a.svg"
                alt="沿河商住复合剖面图占位"
                className="w-full rounded border border-ink-deep/10"
              />
              <p className="text-sm text-ink-black">沿街前店后宅，水埠连接货运与日常起居。</p>
            </article>
            <article className="space-y-2 rounded-md border border-ink-deep/15 bg-white/55 p-3">
              <img
                src="/mock/section-riverside-b.svg"
                alt="桥头节点剖面图占位"
                className="w-full rounded border border-ink-deep/10"
              />
              <p className="text-sm text-ink-black">桥头形成商业聚集，立面尺度顺应街巷行走视域。</p>
            </article>
          </section>
        ) : null}

        <section className="mt-4 space-y-2 border-t border-ink-deep/10 pt-4">
          <p className="text-xs tracking-[0.16em] text-ink-tile">视图状态</p>
          <div className="flex items-center justify-between rounded-md border border-ink-deep/15 bg-white/55 px-3 py-2 text-xs text-ink-deep/80">
            <span>道路样本</span>
            <span>{roadMetrics.length} 条</span>
          </div>
          <div className="flex items-center justify-between rounded-md border border-ink-deep/15 bg-white/55 px-3 py-2 text-xs text-ink-deep/80">
            <span>商铺样本</span>
            <span>{shopCount} 个</span>
          </div>
        </section>
      </section>

      <section className="absolute bottom-6 right-6 z-30 w-[232px] space-y-4 rounded-lg border border-ink-deep/10 bg-ink-paper/85 p-4 shadow-panel backdrop-blur-md">
        <div className="space-y-2">
          <p className="flex items-center gap-2 text-xs tracking-[0.18em] text-ink-tile">
            <Network className="h-3.5 w-3.5" />
            图例
          </p>
          <div className="h-2 w-full rounded-full bg-gradient-to-r from-[#5B89A6] via-[#7e7f83] to-[#C83C23]" />
          <div className="flex justify-between text-xs text-ink-deep/70">
            <span>低整合度</span>
            <span>高整合度</span>
          </div>
          {stage === 'micro' ? (
            <div className="space-y-1 border-t border-ink-deep/10 pt-2 text-xs text-ink-deep/80">
              <p className="flex items-center gap-2">
                <span className="inline-block h-2.5 w-2.5 rounded-full bg-ink-cinnabar" /> 商铺
              </p>
              <p className="flex items-center gap-2">
                <span className="inline-block h-2.5 w-2.5 rounded-full bg-ink-deep" /> 民居
              </p>
              <p className="flex items-center gap-2">
                <span className="inline-block h-2.5 w-2.5 rounded-full bg-ink-tile" /> 桥梁
              </p>
            </div>
          ) : null}
        </div>
        <div className="space-y-2">
          <p className="flex items-center gap-2 text-xs tracking-[0.18em] text-ink-tile">
            <Building2 className="h-3.5 w-3.5" />
            地图缩放
          </p>
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => adjustZoom(0.7)}
              disabled={!canZoomIn}
              className="flex-1 rounded border border-ink-deep/20 bg-white/80 py-1 text-lg text-ink-deep transition hover:bg-white disabled:cursor-not-allowed disabled:opacity-40"
            >
              +
            </button>
            <button
              type="button"
              onClick={() => adjustZoom(-0.7)}
              disabled={!canZoomOut}
              className="flex-1 rounded border border-ink-deep/20 bg-white/80 py-1 text-lg text-ink-deep transition hover:bg-white disabled:cursor-not-allowed disabled:opacity-40"
            >
              -
            </button>
          </div>
          <p className="text-xs text-ink-deep/70">当前缩放级别 {viewState.zoom.toFixed(1)}</p>
        </div>
      </section>
    </main>
  )
}

export default App
