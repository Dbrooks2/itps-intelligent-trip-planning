'use client'

import { useEffect, useState } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'

export function ApiTest() {
  const [apiStatus, setApiStatus] = useState<string>('Testing...')
  const [tripsData, setTripsData] = useState<any>(null)
  const [error, setError] = useState<string | null>(null)

  const testApi = async () => {
    setApiStatus('Testing...')
    setError(null)
    
    try {
      // Test health endpoint
      const healthResponse = await fetch('http://localhost:8000/health')
      if (!healthResponse.ok) {
        throw new Error(`Health check failed: ${healthResponse.status}`)
      }
      const healthData = await healthResponse.json()
      console.log('Health data:', healthData)
      
      // Test trips endpoint
      const tripsResponse = await fetch('http://localhost:8000/api/v1/trips')
      if (!tripsResponse.ok) {
        throw new Error(`Trips API failed: ${tripsResponse.status}`)
      }
      const tripsData = await tripsResponse.json()
      console.log('Trips data:', tripsData)
      
      setTripsData(tripsData)
      setApiStatus(`✅ API Working! Found ${tripsData.trips?.length || 0} trips`)
      
    } catch (err) {
      const errorMsg = err instanceof Error ? err.message : 'Unknown error'
      setError(errorMsg)
      setApiStatus('❌ API Connection Failed')
      console.error('API Test Error:', err)
    }
  }

  useEffect(() => {
    testApi()
  }, [])

  return (
    <Card className="mb-4">
      <CardHeader>
        <CardTitle>🔧 API Connection Test</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="space-y-4">
          <div className="font-medium">{apiStatus}</div>
          
          {error && (
            <div className="text-red-600 bg-red-50 p-3 rounded">
              Error: {error}
            </div>
          )}
          
          {tripsData && (
            <div className="bg-green-50 p-3 rounded">
              <div className="font-medium">✅ API Data Retrieved:</div>
              <div className="text-sm mt-2">
                Trips: {tripsData.trips?.length || 0}
              </div>
              {tripsData.trips?.slice(0, 3).map((trip: any, i: number) => (
                <div key={i} className="text-xs mt-1">
                  • {trip.trip_id}: {trip.origin_airport} → {trip.destination_airport}
                </div>
              ))}
            </div>
          )}
          
          <Button onClick={testApi} variant="outline">
            🔄 Test Again
          </Button>
        </div>
      </CardContent>
    </Card>
  )
}
