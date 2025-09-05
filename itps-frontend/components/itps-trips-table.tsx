'use client'

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { Plane, Users, MapPin, ExternalLink } from 'lucide-react'
import { Trip, formatDate, getStatusColor } from '@/lib/itps-api'

interface ITSPTripsTableProps {
  trips: Trip[]
}

export function ITSPTripsTable({ trips }: ITSPTripsTableProps) {
  const tripsArray = Array.isArray(trips) ? trips : []
  
  if (tripsArray.length === 0) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Active Trips</CardTitle>
          <CardDescription>No trips found</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="text-center py-8 text-muted-foreground">
            <Plane className="h-12 w-12 mx-auto mb-4 opacity-50" />
            <p>No trips available.</p>
            <p className="text-sm">Send an email to testsetcape@gmail.com to create a trip automatically!</p>
          </div>
        </CardContent>
      </Card>
    )
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Plane className="h-5 w-5" />
          All Trips ({tripsArray.length})
        </CardTitle>
        <CardDescription>
          Manage and monitor all flight operations ({tripsArray.filter(t => t.status === 'created').length} created, {tripsArray.filter(t => t.status === 'active').length} active)
        </CardDescription>
      </CardHeader>
      <CardContent>
        <div className="rounded-md border">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Trip ID</TableHead>
                <TableHead>Aircraft</TableHead>
                <TableHead>Route</TableHead>
                <TableHead>Passengers</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Created</TableHead>
                <TableHead>Confidence</TableHead>
                <TableHead>Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {tripsArray.map((trip) => (
                <TableRow key={trip.trip_id}>
                  <TableCell className="font-medium">
                    {trip.trip_id}
                    {trip.client_email && (
                      <div className="text-xs text-muted-foreground">
                        {trip.client_email}
                      </div>
                    )}
                  </TableCell>
                  <TableCell>
                    <div className="flex items-center gap-2">
                      <Plane className="h-4 w-4 text-muted-foreground" />
                      {trip.aircraft_type || 'TBD'}
                    </div>
                  </TableCell>
                  <TableCell>
                    <div className="flex items-center gap-1">
                      <MapPin className="h-4 w-4 text-muted-foreground" />
                      <span>
                        {trip.origin_airport || 'TBD'} → {trip.destination_airport || 'TBD'}
                      </span>
                    </div>
                  </TableCell>
                  <TableCell>
                    <div className="flex items-center gap-2">
                      <Users className="h-4 w-4 text-muted-foreground" />
                      {trip.passenger_count || 0}
                    </div>
                  </TableCell>
                  <TableCell>
                    <Badge className={getStatusColor(trip.status)}>
                      {trip.status.toUpperCase()}
                    </Badge>
                  </TableCell>
                  <TableCell>
                    <div className="text-sm">
                      {formatDate(trip.created_at)}
                    </div>
                  </TableCell>
                  <TableCell>
                    {trip.confidence_score && (
                      <div className="flex items-center gap-2">
                        <div className="w-16 bg-gray-200 rounded-full h-2">
                          <div
                            className="bg-blue-600 h-2 rounded-full"
                            style={{ width: `${trip.confidence_score * 100}%` }}
                          />
                        </div>
                        <span className="text-xs text-muted-foreground">
                          {Math.round(trip.confidence_score * 100)}%
                        </span>
                      </div>
                    )}
                  </TableCell>
                  <TableCell>
                    <Button variant="ghost" size="sm" asChild>
                      <a 
                        href={`http://localhost:8000/api/v1/trips/${trip.trip_id}`} 
                        target="_blank" 
                        rel="noopener noreferrer"
                        className="flex items-center gap-1"
                      >
                        <ExternalLink className="h-3 w-3" />
                        View
                      </a>
                    </Button>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      </CardContent>
    </Card>
  )
}
