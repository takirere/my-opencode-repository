import { useMemo } from 'react'
import ReactECharts from 'echarts-for-react'
import type { EChartsOption } from 'echarts'
import { getRoadHeatColor } from '../utils/colorScale'
import type { ChartDatum, RoadMetric } from '../types/geo'

type Props = {
  roadMetrics: RoadMetric[]
  activeRoadId: string | null
  onHoverRoad: (roadId: string | null) => void
  onSelectRoad: (roadId: string) => void
}

function SyntaxScatterChart({
  roadMetrics,
  activeRoadId,
  onHoverRoad,
  onSelectRoad,
}: Props) {
  const data = useMemo(() => {
    return roadMetrics.map<ChartDatum>((road) => {
      const [r, g, b] = getRoadHeatColor(road.integration)
      const isActive = road.id === activeRoadId

      return {
        value: [road.integration, road.shopDensity],
        roadId: road.id,
        roadName: road.name,
        integration: road.integration,
        shopDensity: road.shopDensity,
        shopCount: road.shopCount,
        symbolSize: 11 + road.shopCount * 2 + (isActive ? 6 : 0),
        itemStyle: {
          color: `rgba(${r}, ${g}, ${b}, 0.9)`,
          borderColor: isActive ? '#1A1A1A' : 'rgba(74, 90, 106, 0.4)',
          borderWidth: isActive ? 2.2 : 1.2,
          shadowColor: 'rgba(26, 26, 26, 0.14)',
          shadowBlur: 7,
        },
      }
    })
  }, [roadMetrics, activeRoadId])

  const option = useMemo<EChartsOption>(
    () => ({
      backgroundColor: 'transparent',
      grid: {
        left: 42,
        right: 18,
        top: 34,
        bottom: 40,
      },
      tooltip: {
        trigger: 'item',
        borderWidth: 1,
        borderColor: 'rgba(74, 90, 106, 0.35)',
        backgroundColor: 'rgba(245, 245, 245, 0.96)',
        textStyle: {
          color: '#333333',
          fontSize: 12,
        },
        formatter: (params: any) => {
          const datum = params?.data as ChartDatum | undefined

          if (!datum) {
            return ''
          }

          return [
            `<div style="min-width:180px;font-family:'Noto Serif SC','Source Han Serif SC',serif;">`,
            `<div style="font-size:13px;color:#1A1A1A;margin-bottom:6px;border-bottom:1px solid rgba(74,90,106,0.2);padding-bottom:4px;">${datum.roadName}</div>`,
            `<div>整合度: <strong style="color:#C83C23;">${datum.integration.toFixed(2)}</strong></div>`,
            `<div>商铺数量: <strong>${datum.shopCount}</strong></div>`,
            `<div>商铺密度: <strong>${datum.shopDensity.toFixed(2)} / 100m</strong></div>`,
            '</div>',
          ].join('')
        },
      },
      xAxis: {
        name: '整合度',
        min: 0,
        max: 1,
        nameTextStyle: {
          color: '#4A5A6A',
          fontSize: 11,
        },
        axisLine: {
          lineStyle: {
            color: 'rgba(74, 90, 106, 0.5)',
          },
        },
        axisLabel: {
          color: '#333333',
          fontSize: 11,
        },
        splitLine: {
          lineStyle: {
            color: 'rgba(74, 90, 106, 0.15)',
          },
        },
      },
      yAxis: {
        name: '商铺密度 (每100m)',
        min: 0,
        nameTextStyle: {
          color: '#4A5A6A',
          fontSize: 11,
        },
        axisLine: {
          lineStyle: {
            color: 'rgba(74, 90, 106, 0.5)',
          },
        },
        axisLabel: {
          color: '#333333',
          fontSize: 11,
        },
        splitLine: {
          lineStyle: {
            color: 'rgba(74, 90, 106, 0.12)',
          },
        },
      },
      series: [
        {
          type: 'scatter',
          data: data as unknown as Record<string, unknown>[],
          emphasis: {
            scale: true,
          },
        } as Record<string, unknown>,
      ],
    }),
    [data],
  )

  const events = useMemo(
    () => ({
      mouseover: (params: any) => {
        const roadId = (params?.data as ChartDatum | undefined)?.roadId

        if (roadId) {
          onHoverRoad(roadId)
        }
      },
      mouseout: () => {
        onHoverRoad(null)
      },
      click: (params: any) => {
        const roadId = (params?.data as ChartDatum | undefined)?.roadId

        if (roadId) {
          onSelectRoad(roadId)
        }
      },
    }),
    [onHoverRoad, onSelectRoad],
  )

  return (
    <ReactECharts
      option={option}
      onEvents={events}
      notMerge={true}
      style={{ height: '280px', width: '100%' }}
    />
  )
}

export default SyntaxScatterChart
