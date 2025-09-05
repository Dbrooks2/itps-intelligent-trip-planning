'use client'

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Progress } from '@/components/ui/progress'
import { Badge } from '@/components/ui/badge'
import { 
  Brain, 
  DollarSign, 
  TrendingUp, 
  Mail, 
  BarChart3, 
  Target,
  Zap,
  CheckCircle
} from 'lucide-react'
import { MLDashboard, formatCurrency } from '@/lib/itps-api'

interface ITSPMLInsightsProps {
  data: MLDashboard
}

export function ITSPMLInsights({ data }: ITSPMLInsightsProps) {
  return (
    <div className="space-y-6">
      {/* ML Status Header */}
      <Card className="border-green-200 bg-green-50">
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-green-800">
            <Brain className="h-5 w-5" />
            Machine Learning Status
          </CardTitle>
          <CardDescription>
            AI-powered insights and automation are active
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex items-center gap-2">
            <CheckCircle className="h-5 w-5 text-green-600" />
            <span className="font-medium text-green-800">All ML systems operational</span>
          </div>
        </CardContent>
      </Card>

      {/* Performance Metrics */}
      <div className="grid gap-4 md:grid-cols-3">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Email Classification</CardTitle>
            <Mail className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {Math.round((data.ml_performance?.email_classification_accuracy ?? 0) * 100)}%
            </div>
            <Progress 
              value={(data.ml_performance?.email_classification_accuracy ?? 0) * 100} 
              className="mt-2"
            />
            <p className="text-xs text-muted-foreground mt-2">
              Classification accuracy
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Pricing Prediction</CardTitle>
            <DollarSign className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {Math.round((data.ml_performance?.pricing_prediction_confidence ?? 0) * 100)}%
            </div>
            <Progress 
              value={(data.ml_performance?.pricing_prediction_confidence ?? 0) * 100} 
              className="mt-2"
            />
            <p className="text-xs text-muted-foreground mt-2">
              Prediction confidence
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Demand Forecast</CardTitle>
            <BarChart3 className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {Math.round((data.ml_performance?.demand_forecast_accuracy ?? 0) * 100)}%
            </div>
            <Progress 
              value={(data.ml_performance?.demand_forecast_accuracy ?? 0) * 100} 
              className="mt-2"
            />
            <p className="text-xs text-muted-foreground mt-2">
              Forecast accuracy
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Cost Optimization */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <DollarSign className="h-5 w-5" />
            Cost Optimization
          </CardTitle>
          <CardDescription>
            AI-driven cost savings and efficiency improvements
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid gap-4 md:grid-cols-2">
            <div className="space-y-2">
              <div className="text-3xl font-bold text-green-600">
                {formatCurrency(data.cost_optimization?.potential_monthly_savings ?? 0)}
              </div>
              <div className="text-sm text-muted-foreground">
                Potential monthly savings
              </div>
            </div>
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <span className="text-sm">Pricing Optimization</span>
                <Badge variant={data.cost_optimization?.pricing_optimization_active ? "default" : "secondary"}>
                  {data.cost_optimization?.pricing_optimization_active ? "Active" : "Inactive"}
                </Badge>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-sm">Vendor Selection</span>
                <Badge variant={data.cost_optimization?.vendor_selection_optimized ? "default" : "secondary"}>
                  {data.cost_optimization?.vendor_selection_optimized ? "Optimized" : "Standard"}
                </Badge>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Demand Insights */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <TrendingUp className="h-5 w-5" />
            Demand Insights
          </CardTitle>
          <CardDescription>
            7-day booking predictions and capacity planning
          </CardDescription>
        </CardHeader>
        <CardContent>
                      <div className="grid gap-4 md:grid-cols-3">
            <div className="text-center">
              <div className="text-2xl font-bold text-blue-600">
                {data.demand_insights?.next_7_days_total ?? 0}
              </div>
              <div className="text-sm text-muted-foreground">
                Total bookings (7 days)
              </div>
            </div>
            <div className="text-center">
              <div className="text-2xl font-bold text-purple-600">
                {data.demand_insights?.daily_average ?? 0}
              </div>
              <div className="text-sm text-muted-foreground">
                Daily average
              </div>
            </div>
            <div className="text-center">
              <div className="text-2xl font-bold text-orange-600">
                {data.demand_insights?.peak_demand_days ?? 0}
              </div>
              <div className="text-sm text-muted-foreground">
                Peak demand days
              </div>
            </div>
          </div>
          
          {data.demand_insights?.next_peak_day && (
            <div className="mt-4 p-3 bg-orange-50 rounded-lg border border-orange-200">
              <div className="flex items-center gap-2 text-orange-800">
                <Target className="h-4 w-4" />
                <span className="font-medium">Next peak demand day:</span>
                <span>{new Date(data.demand_insights.next_peak_day).toLocaleDateString()}</span>
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Recent Activity */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Zap className="h-5 w-5" />
            Recent Activity
          </CardTitle>
          <CardDescription>
            Today's ML automation activity
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid gap-4 md:grid-cols-3">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-blue-100 rounded-lg">
                <Mail className="h-4 w-4 text-blue-600" />
              </div>
              <div>
                <div className="text-2xl font-bold">{data.recent_activity?.emails_processed_today ?? 0}</div>
                <div className="text-sm text-muted-foreground">Emails processed</div>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <div className="p-2 bg-green-100 rounded-lg">
                <BarChart3 className="h-4 w-4 text-green-600" />
              </div>
              <div>
                <div className="text-2xl font-bold">{data.recent_activity?.predictions_made_today ?? 0}</div>
                <div className="text-sm text-muted-foreground">Predictions made</div>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <div className="p-2 bg-purple-100 rounded-lg">
                <Target className="h-4 w-4 text-purple-600" />
              </div>
              <div>
                <div className="text-2xl font-bold">{data.recent_activity?.auto_created_trips ?? 0}</div>
                <div className="text-sm text-muted-foreground">Auto-created trips</div>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
