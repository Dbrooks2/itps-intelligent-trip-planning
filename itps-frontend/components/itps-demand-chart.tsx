'use client'

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { TrendingUp, Calendar, Users, DollarSign } from 'lucide-react'
import { DemandForecast } from '@/lib/itps-api'
import { Area, AreaChart, ResponsiveContainer, XAxis, YAxis, CartesianGrid, Tooltip } from 'recharts'

interface ITSPDemandChartProps {
  forecasts: DemandForecast[]
}

export function ITSPDemandChart({ forecasts }: ITSPDemandChartProps) {
  // Prepare chart data
  const chartData = forecasts.map(forecast => ({
    date: new Date(forecast.date).toLocaleDateString('en-US', { 
      month: 'short', 
      day: 'numeric' 
    }),
    bookings: Math.round(forecast.predicted_bookings * 10) / 10,
    lowerBound: Math.round(forecast.confidence_interval[0] * 10) / 10,
    upperBound: Math.round(forecast.confidence_interval[1] * 10) / 10,
    category: forecast.demand_category,
    pricing: forecast.pricing_multiplier,
    crew: forecast.recommended_crew
  }))

  const getDemandColor = (category: string) => {
    const colors = {
      'low': 'bg-blue-100 text-blue-800',
      'medium': 'bg-yellow-100 text-yellow-800',
      'high': 'bg-orange-100 text-orange-800',
      'peak': 'bg-red-100 text-red-800'
    }
    return colors[category as keyof typeof colors] || 'bg-gray-100 text-gray-800'
  }

  const totalDemand = forecasts.reduce((sum, f) => sum + f.predicted_bookings, 0)
  const averageDemand = totalDemand / forecasts.length
  const peakDays = forecasts.filter(f => f.demand_category === 'peak').length

  return (
    <div className="space-y-6">
      {/* Summary Cards */}
      <div className="grid gap-4 md:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">7-Day Total</CardTitle>
            <TrendingUp className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{Math.round(totalDemand * 10) / 10}</div>
            <p className="text-xs text-muted-foreground">
              Predicted bookings
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Daily Average</CardTitle>
            <Calendar className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{Math.round(averageDemand * 10) / 10}</div>
            <p className="text-xs text-muted-foreground">
              Bookings per day
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Peak Days</CardTitle>
            <Users className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{peakDays}</div>
            <p className="text-xs text-muted-foreground">
              High demand periods
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Avg Pricing</CardTitle>
            <DollarSign className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {Math.round((forecasts.reduce((sum, f) => sum + f.pricing_multiplier, 0) / forecasts.length) * 100) / 100}x
            </div>
            <p className="text-xs text-muted-foreground">
              Price multiplier
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Demand Chart */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <TrendingUp className="h-5 w-5" />
            7-Day Demand Forecast
          </CardTitle>
          <CardDescription>
            Predicted booking volume with confidence intervals
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="h-80">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="date" />
                <YAxis />
                <Tooltip 
                  content={({ active, payload, label }) => {
                    if (active && payload && payload.length) {
                      const data = payload[0].payload
                      return (
                        <div className="bg-white p-3 border rounded-lg shadow-lg">
                          <div className="font-medium">{label}</div>
                          <div className="text-blue-600">
                            Bookings: {data.bookings}
                          </div>
                          <div className="text-gray-500 text-sm">
                            Range: {data.lowerBound} - {data.upperBound}
                          </div>
                          <div className="text-sm flex items-center gap-2">
                            <span>Category:</span>
                            <Badge className={getDemandColor(data.category)}>{data.category}</Badge>
                          </div>
                          <div className="text-sm">Pricing: {data.pricing}x</div>
                          <div className="text-sm">Crew: {data.crew}</div>
                        </div>
                      )
                    }
                    return null
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="upperBound"
                  stackId="1"
                  stroke="#3b82f6"
                  fill="#3b82f6"
                  fillOpacity={0.1}
                />
                <Area
                  type="monotone"
                  dataKey="bookings"
                  stackId="2"
                  stroke="#3b82f6"
                  fill="#3b82f6"
                  fillOpacity={0.3}
                />
                <Area
                  type="monotone"
                  dataKey="lowerBound"
                  stackId="1"
                  stroke="#3b82f6"
                  fill="#ffffff"
                  fillOpacity={1}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </CardContent>
      </Card>

      {/* Daily Breakdown */}
      <Card>
        <CardHeader>
          <CardTitle>Daily Breakdown</CardTitle>
          <CardDescription>
            Detailed forecast for each day
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-3">
            {forecasts.map((forecast, index) => (
              <div key={index} className="flex items-center justify-between p-3 border rounded-lg">
                <div className="flex items-center gap-3">
                  <div className="text-sm font-medium min-w-[80px]">
                    {new Date(forecast.date).toLocaleDateString('en-US', { 
                      weekday: 'short',
                      month: 'short', 
                      day: 'numeric' 
                    })}
                  </div>
                  <Badge className={getDemandColor(forecast.demand_category)}>
                    {forecast.demand_category}
                  </Badge>
                </div>
                <div className="flex items-center gap-6 text-sm">
                  <div className="text-center">
                    <div className="font-medium">{Math.round(forecast.predicted_bookings * 10) / 10}</div>
                    <div className="text-muted-foreground">Bookings</div>
                  </div>
                  <div className="text-center">
                    <div className="font-medium">{forecast.pricing_multiplier}x</div>
                    <div className="text-muted-foreground">Pricing</div>
                  </div>
                  <div className="text-center">
                    <div className="font-medium">{forecast.recommended_crew}</div>
                    <div className="text-muted-foreground">Crew</div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
