'use client'

import { useEffect, useState } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Progress } from '@/components/ui/progress'
import { Input } from '@/components/ui/input'
import { 
  Plane, 
  Users, 
  MapPin, 
  Clock, 
  DollarSign, 
  Brain,
  TrendingUp,
  AlertCircle,
  CheckCircle,
  XCircle,
  Loader2,
  Mail,
  BarChart3,
  ChevronDown,
  ChevronUp,
  Search
} from 'lucide-react'
import { 
  itpsApi, 
  Trip, 
  MLDashboard, 
  DemandForecast, 
  formatCurrency, 
  formatDate, 
  getStatusColor 
} from '@/lib/itps-api'
import { ITSPTripsTable } from '@/components/itps-trips-table'
import { ITSPMLInsights } from '@/components/itps-ml-insights'
// import { ApiTest } from '@/components/api-test'
import { useNavigation } from '@/components/navigation-context'
import dynamic from 'next/dynamic'

// Lazy load the chart component to improve initial load time
const ITSPDemandChart = dynamic(() => import('@/components/itps-demand-chart').then(mod => ({ default: mod.ITSPDemandChart })), {
  loading: () => <div className="flex items-center justify-center h-64"><Loader2 className="h-8 w-8 animate-spin" /><span className="ml-2">Loading chart...</span></div>
})

export function ITSPDashboard() {
  const [trips, setTrips] = useState<Trip[]>([])
  const [mlData, setMLData] = useState<MLDashboard | null>(null)
  const [demandForecast, setDemandForecast] = useState<DemandForecast[] | null>(null)
  const [emailData, setEmailData] = useState<any>(null)
  const [vendorQuotes, setVendorQuotes] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [lastUpdated, setLastUpdated] = useState<Date>(new Date())
  const [collapsedCategories, setCollapsedCategories] = useState<Set<string>>(new Set())
  const [categorySearches, setCategorySearches] = useState<Record<string, string>>({})
  const { activeTab, setActiveTab } = useNavigation()

  const fetchData = async () => {
    try {
      setLoading(trips.length === 0) // Only show loading on initial load
      setError(null)

      // Fetch essential data first (trips), then optional data
      const tripsData = await itpsApi.getTrips()
      console.log('Fetched trips data:', tripsData)
      setTrips(tripsData)

      // Fetch ML data only if needed (non-blocking)
      Promise.allSettled([
        itpsApi.getMLDashboard(),
        itpsApi.getDemandForecast(7),
        itpsApi.getEmailData(),
        itpsApi.getVendorQuotes()
      ]).then(([mlDashboard, demandData, emailInfo, quotesData]) => {
        if (mlDashboard.status === 'fulfilled') {
          setMLData(mlDashboard.value)
        }
        if (demandData.status === 'fulfilled') {
          setDemandForecast(demandData.value.forecasts)
        }
        if (emailInfo.status === 'fulfilled') {
          setEmailData(emailInfo.value)
        }
        if (quotesData.status === 'fulfilled') {
          setVendorQuotes(quotesData.value)
        }
      }).catch(err => {
        console.warn('ML data fetch failed:', err)
      })

      setLastUpdated(new Date())
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch data')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchData()
    
    // Auto-refresh every 2 minutes instead of 30 seconds
    const interval = setInterval(fetchData, 120000)
    return () => clearInterval(interval)
  }, [])

  if (loading && trips.length === 0) {
    return (
      <div className="flex items-center justify-center h-64">
        <Loader2 className="h-8 w-8 animate-spin" />
        <span className="ml-2">Loading ITPS Dashboard...</span>
      </div>
    )
  }

  if (error && trips.length === 0) {
    return (
      <Alert variant="destructive">
        <AlertCircle className="h-4 w-4" />
        <AlertTitle>Connection Error</AlertTitle>
        <AlertDescription>
          Failed to connect to ITPS API: {error}
          <Button variant="outline" size="sm" onClick={fetchData} className="ml-2">
            Retry
          </Button>
        </AlertDescription>
      </Alert>
    )
  }

  const allTrips = Array.isArray(trips) ? trips : []
  const activeTrips = allTrips.filter(t => t.status === 'active' || t.status === 'created')
  const completedTrips = allTrips.filter(t => t.status === 'completed')
  const totalPassengers = allTrips.reduce((sum, trip) => sum + (trip.passenger_count || 0), 0)

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">ITPS Dashboard</h1>
          <p className="text-muted-foreground">
            Intelligent Trip Planning System - Last updated {formatDate(lastUpdated.toISOString())}
          </p>
        </div>
        <div className="flex items-center gap-2">
          {mlData?.ml_enabled && (
            <Badge variant="secondary" className="bg-green-100 text-green-800">
              <Brain className="h-3 w-3 mr-1" />
              ML Active
            </Badge>
          )}
          <Button variant="outline" onClick={fetchData} disabled={loading}>
            {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Refresh'}
          </Button>
        </div>
      </div>

      {/* Key Metrics Cards */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Active Trips</CardTitle>
            <Plane className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{activeTrips.length}</div>
            <p className="text-xs text-muted-foreground">
              {allTrips.length} total trips ({completedTrips.length} completed)
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Passengers</CardTitle>
            <Users className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{totalPassengers}</div>
            <p className="text-xs text-muted-foreground">
              Across all active trips
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">ML Predictions</CardTitle>
            <Brain className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {mlData?.recent_activity?.predictions_made_today ?? 0}
            </div>
            <p className="text-xs text-muted-foreground">
              Made today
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Cost Savings</CardTitle>
            <DollarSign className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {mlData?.cost_optimization?.potential_monthly_savings 
                ? formatCurrency(mlData.cost_optimization.potential_monthly_savings)
                : '$0'
              }
            </div>
            <p className="text-xs text-muted-foreground">
              Potential monthly savings
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Main Content Tabs */}
      <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-4">
        <TabsList>
          <TabsTrigger value="dashboard">Dashboard</TabsTrigger>
          <TabsTrigger value="trips">Active Trips</TabsTrigger>
          <TabsTrigger value="ml-insights">ML Insights</TabsTrigger>
          <TabsTrigger value="demand">Demand Forecast</TabsTrigger>
          <TabsTrigger value="email">Email Processing</TabsTrigger>
          <TabsTrigger value="vendor-quotes">Vendor Quotes</TabsTrigger>
        </TabsList>

        <TabsContent value="dashboard" className="space-y-4">
          {/* Demand Chart */}
          {demandForecast && demandForecast.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <BarChart3 className="h-5 w-5" />
                  7-Day Demand Forecast
                </CardTitle>
                <CardDescription>
                  Predicted booking volume for the next week
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="h-64">
                  <ITSPDemandChart forecasts={demandForecast} />
                </div>
              </CardContent>
            </Card>
          )}

          {/* Charts Section */}
          <div className="grid gap-4 md:grid-cols-2">
            {/* Mini ML Insights */}
            {mlData && (
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Brain className="h-5 w-5" />
                    ML Performance
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="space-y-2">
                    <div className="flex justify-between text-sm">
                      <span>Email Classification</span>
                      <span>{Math.round((mlData.ml_performance?.email_classification_accuracy ?? 0) * 100)}%</span>
                    </div>
                    <Progress value={(mlData.ml_performance?.email_classification_accuracy ?? 0) * 100} className="h-2" />
                  </div>
                  <div className="space-y-2">
                    <div className="flex justify-between text-sm">
                      <span>Pricing Prediction</span>
                      <span>{Math.round((mlData.ml_performance?.pricing_prediction_confidence ?? 0) * 100)}%</span>
                    </div>
                    <Progress value={(mlData.ml_performance?.pricing_prediction_confidence ?? 0) * 100} className="h-2" />
                  </div>
                  <div className="space-y-2">
                    <div className="flex justify-between text-sm">
                      <span>Demand Forecast</span>
                      <span>{Math.round((mlData.ml_performance?.demand_forecast_accuracy ?? 0) * 100)}%</span>
                    </div>
                    <Progress value={(mlData.ml_performance?.demand_forecast_accuracy ?? 0) * 100} className="h-2" />
                  </div>
                </CardContent>
              </Card>
            )}

            {/* Recent Trips */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Plane className="h-5 w-5" />
                  Recent Trips
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {allTrips.slice(0, 5).map((trip, index) => (
                    <div key={index} className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <div className="w-2 h-2 bg-blue-600 rounded-full"></div>
                        <div>
                          <div className="text-sm font-medium">
                            {trip.origin_airport} → {trip.destination_airport}
                          </div>
                          <div className="text-xs text-muted-foreground">
                            {trip.aircraft_type} • {trip.passenger_count} pax
                          </div>
                        </div>
                      </div>
                      <div className="text-xs text-muted-foreground">
                        {trip.status}
                      </div>
                    </div>
                  ))}
                  {allTrips.length === 0 && (
                    <div className="text-sm text-muted-foreground text-center py-4">
                      No trips available
                    </div>
                  )}
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Demand Chart */}
          {demandForecast && demandForecast.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <BarChart3 className="h-5 w-5" />
                  7-Day Demand Forecast
                </CardTitle>
                <CardDescription>
                  Predicted booking volume for the next week
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="h-64">
                  <ITSPDemandChart forecasts={demandForecast} />
                </div>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        <TabsContent value="trips" className="space-y-4">
          <ITSPTripsTable trips={allTrips} />
        </TabsContent>

        <TabsContent value="ml-insights" className="space-y-4">
          {mlData ? (
            <ITSPMLInsights data={mlData} />
          ) : (
            <Card>
              <CardHeader>
                <CardTitle>ML Insights</CardTitle>
                <CardDescription>Machine learning insights are not available</CardDescription>
              </CardHeader>
              <CardContent>
                <Alert>
                  <AlertCircle className="h-4 w-4" />
                  <AlertTitle>ML Components Disabled</AlertTitle>
                  <AlertDescription>
                    Enable ML components in the backend to see intelligent insights and predictions.
                  </AlertDescription>
                </Alert>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        <TabsContent value="demand" className="space-y-4">
          {demandForecast && demandForecast.length > 0 ? (
            <ITSPDemandChart forecasts={demandForecast} />
          ) : (
            <Card>
              <CardHeader>
                <CardTitle>Demand Forecast</CardTitle>
                <CardDescription>7-day booking demand prediction</CardDescription>
              </CardHeader>
              <CardContent>
                <Alert>
                  <AlertCircle className="h-4 w-4" />
                  <AlertTitle>No Forecast Data</AlertTitle>
                  <AlertDescription>
                    Demand forecasting data is not available. Check ML components status.
                  </AlertDescription>
                </Alert>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        <TabsContent value="email" className="space-y-4">
          {/* Email Summary */}
          {emailData?.summary && (
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-sm font-medium">Total Emails</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold">{emailData.summary.total_emails}</div>
                  <p className="text-xs text-muted-foreground">Processed today</p>
                </CardContent>
              </Card>
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-sm font-medium">Trip Requests</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold text-blue-600">{emailData.summary.trip_requests}</div>
                  <p className="text-xs text-muted-foreground">{emailData.summary.auto_created_trips} auto-created</p>
                </CardContent>
              </Card>
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-sm font-medium">Classification Accuracy</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold text-green-600">
                    {Math.round(emailData.summary.classification_accuracy * 100)}%
                  </div>
                  <p className="text-xs text-muted-foreground">ML performance</p>
                </CardContent>
              </Card>
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-sm font-medium">Categories</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold text-purple-600">
                    {Object.keys(emailData.categories || {}).length}
                  </div>
                  <p className="text-xs text-muted-foreground">Email types</p>
                </CardContent>
              </Card>
            </div>
          )}

          {/* Email Categories in Columns */}
          {emailData?.categories && (
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
              {Object.entries(emailData.categories).map(([category, emails]) => (
                <Card key={category} className="flex flex-col h-fit">
                  <CardHeader className="pb-3">
                    <CardTitle className="flex items-center justify-between text-base">
                      <span className="flex items-center gap-2">
                        <Mail className="h-4 w-4" />
                        {category}
                      </span>
                      <Badge variant="secondary" className="text-xs">{emails.length}</Badge>
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="flex-1">
                    <div className="space-y-3">
                      {emails.map((email: any) => (
                        <div key={email.id} className="border rounded-lg p-3 space-y-2">
                          <div className="space-y-1">
                            <div className="font-medium text-sm leading-tight">{email.subject}</div>
                            <div className="text-xs text-muted-foreground">From: {email.from}</div>
                            <div className="text-xs text-muted-foreground">
                              {new Date(email.timestamp).toLocaleString()}
                            </div>
                          </div>
                          
                          <div className="flex flex-wrap items-center gap-1">
                            <Badge 
                              variant={email.status === 'Trip Created' ? 'default' : 
                                      email.status === 'Processing' ? 'secondary' :
                                      email.status === 'Needs Review' ? 'destructive' : 'outline'}
                              className="text-xs"
                            >
                              {email.status}
                            </Badge>
                            <Badge variant="outline" className="text-xs">
                              {Math.round(email.confidence * 100)}%
                            </Badge>
                          </div>
                          
                          {/* Extracted Information - Compact View */}
                          {email.extracted_info && Object.keys(email.extracted_info).length > 0 && (
                            <div className="mt-2 p-2 bg-muted/30 rounded-md">
                              <div className="text-xs font-medium mb-1">Extracted Info:</div>
                              <div className="space-y-1">
                                {Object.entries(email.extracted_info).slice(0, 4).map(([key, value]) => (
                                  value && (
                                    <div key={key} className="text-xs">
                                      <span className="font-medium capitalize">{key.replace('_', ' ')}:</span>
                                      <span className="ml-1 text-muted-foreground">
                                        {Array.isArray(value) ? value.join(', ') : String(value)}
                                      </span>
                                    </div>
                                  )
                                ))}
                                {Object.keys(email.extracted_info).length > 4 && (
                                  <div className="text-xs text-muted-foreground italic">
                                    +{Object.keys(email.extracted_info).length - 4} more fields...
                                  </div>
                                )}
                              </div>
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}

          {/* Fallback when no email data */}
          {!emailData && (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Mail className="h-5 w-5" />
                  Email Processing
                </CardTitle>
                <CardDescription>
                  Smart email classification and automatic trip creation
                </CardDescription>
              </CardHeader>
              <CardContent>
                <Alert>
                  <Mail className="h-4 w-4" />
                  <AlertTitle>Email Integration Active</AlertTitle>
                  <AlertDescription>
                    Send emails to <strong>testsetcape@gmail.com</strong> to automatically create trips. 
                    The system will classify emails and extract flight details using ML.
                  </AlertDescription>
                </Alert>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        <TabsContent value="vendor-quotes" className="space-y-4">
          {/* Vendor Quotes Summary */}
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-medium">Total Quotes</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">{vendorQuotes.length}</div>
                <p className="text-xs text-muted-foreground">All vendor quotes</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-medium">Pending Quotes</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold text-yellow-600">
                  {vendorQuotes.filter(q => q.status === 'pending').length}
                </div>
                <p className="text-xs text-muted-foreground">Awaiting decision</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-medium">Approved Quotes</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold text-green-600">
                  {vendorQuotes.filter(q => q.status === 'approved').length}
                </div>
                <p className="text-xs text-muted-foreground">Ready to proceed</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-medium">Total Value</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold text-blue-600">
                  ${vendorQuotes.reduce((sum, q) => sum + (q.quote_amount || 0), 0).toLocaleString()}
                </div>
                <p className="text-xs text-muted-foreground">All quotes combined</p>
              </CardContent>
            </Card>
          </div>

          {/* Vendor Quotes by Type */}
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {['FBO', 'Fuel', 'Catering', 'Maintenance', 'Permits'].map(vendorType => {
              const typeQuotes = vendorQuotes.filter(q => q.vendor_type === vendorType);
              if (typeQuotes.length === 0) return null;
              
              return (
                <Card key={vendorType} className="flex flex-col h-fit">
                  <CardHeader className="pb-3">
                    <CardTitle className="flex items-center justify-between text-base">
                      <span className="flex items-center gap-2">
                        <DollarSign className="h-4 w-4" />
                        {vendorType} Services
                      </span>
                      <Badge variant="secondary" className="text-xs">{typeQuotes.length}</Badge>
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="flex-1">
                    <div className="space-y-3">
                      {typeQuotes.map((quote) => (
                        <div key={quote.id} className="border rounded-lg p-3 space-y-2">
                          <div className="space-y-1">
                            <div className="font-medium text-sm leading-tight">{quote.vendor_name}</div>
                            <div className="text-xs text-muted-foreground">
                              Trip: {quote.trip_id} • {quote.airport}
                            </div>
                            <div className="text-xs text-muted-foreground">
                              {quote.service_type}
                            </div>
                          </div>
                          
                          <div className="flex items-center justify-between">
                            <div className="text-lg font-bold text-green-600">
                              ${quote.quote_amount?.toLocaleString()}
                            </div>
                            <Badge 
                              variant={quote.status === 'approved' ? 'default' : 
                                      quote.status === 'pending' ? 'secondary' :
                                      quote.status === 'received' ? 'outline' : 'destructive'}
                              className="text-xs"
                            >
                              {quote.status}
                            </Badge>
                          </div>
                          
                          <div className="flex flex-wrap items-center gap-1 text-xs text-muted-foreground">
                            <span>Response: {quote.response_time}</span>
                            <span>•</span>
                            <span>Confidence: {Math.round(quote.confidence_score * 100)}%</span>
                          </div>
                          
                          {/* Services Included */}
                          {quote.services_included && quote.services_included.length > 0 && (
                            <div className="mt-2 p-2 bg-muted/30 rounded-md">
                              <div className="text-xs font-medium mb-1">Services:</div>
                              <div className="text-xs text-muted-foreground">
                                {quote.services_included.join(', ')}
                              </div>
                            </div>
                          )}
                          
                          <div className="text-xs text-muted-foreground">
                            Valid until: {new Date(quote.valid_until).toLocaleDateString()}
                          </div>
                        </div>
                      ))}
                    </div>
                  </CardContent>
                </Card>
              );
            })}
          </div>

          {/* Fallback when no quotes */}
          {vendorQuotes.length === 0 && (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <DollarSign className="h-5 w-5" />
                  Vendor Quotes
                </CardTitle>
                <CardDescription>
                  No vendor quotes available at the moment
                </CardDescription>
              </CardHeader>
              <CardContent>
                <Alert>
                  <AlertCircle className="h-4 w-4" />
                  <AlertTitle>No Quotes Found</AlertTitle>
                  <AlertDescription>
                    Vendor quotes will appear here once trips are created and vendors respond with pricing.
                  </AlertDescription>
                </Alert>
              </CardContent>
            </Card>
          )}
        </TabsContent>
      </Tabs>
    </div>
  )
}
