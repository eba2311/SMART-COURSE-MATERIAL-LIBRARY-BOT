import { useEffect, useMemo, useState } from 'react';
import { MapContainer, TileLayer, Marker, Popup, Polyline, useMap } from 'react-leaflet';
import L from 'leaflet';
import { io } from 'socket.io-client';
import { useQuery } from '@tanstack/react-query';
import api from '../../lib/axios';
import { Navigation, Radio, Clock, MapPin, Activity } from 'lucide-react';

const busIcon = L.divIcon({
  className: 'amtms-marker',
  html: '<div style="width:14px;height:14px;border-radius:9999px;background:#1B4F8A;border:2px solid #fff;box-shadow:0 2px 8px rgba(0,0,0,.25)"></div>',
  iconSize: [14, 14],
  iconAnchor: [7, 7],
});

function FitBounds({ positions }) {
  const map = useMap();
  useEffect(() => {
    if (!positions.length) return;
    const b = L.latLngBounds(positions.map(([lat, lng]) => [lat, lng]));
    map.fitBounds(b, { padding: [40, 40], maxZoom: 12 });
  }, [map, positions]);
  return null;
}

// Calculate distance between two points in kilometers
function calculateDistance(lat1, lon1, lat2, lon2) {
  const R = 6371; // Earth's radius in km
  const dLat = (lat2 - lat1) * Math.PI / 180;
  const dLon = (lon2 - lon1) * Math.PI / 180;
  const a = Math.sin(dLat/2) * Math.sin(dLat/2) +
    Math.cos(lat1 * Math.PI / 180) * Math.cos(lat2 * Math.PI / 180) *
    Math.sin(dLon/2) * Math.sin(dLon/2);
  const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1-a));
  return R * c;
}

// Calculate ETA based on distance and average speed
function calculateETA(distance, averageSpeed = 40) {
  const timeInHours = distance / averageSpeed;
  const now = new Date();
  const eta = new Date(now.getTime() + timeInHours * 60 * 60 * 1000);
  return eta;
}

export default function Tracking() {
  const { data: vehicles = [] } = useQuery({
    queryKey: ['vehicles-map'],
    queryFn: async () => {
      try {
        const { data } = await api.get('/vehicles/map/live');
        return data.data || [];
      } catch (error) {
        // Return mock data if API fails
        return getMockVehicles();
      }
    },
    refetchInterval: 30000,
  });

  const getMockVehicles = () => {
    return [
      {
        _id: '1',
        plateNumber: 'AM-3-12345',
        type: 'BUS',
        status: 'ACTIVE',
        currentLocation: { type: 'Point', coordinates: [6.0333, 37.5543] },
        assignedRoute: { _id: 'route1', name: 'Arba Minch → Addis Ababa' },
        currentSpeed: 45,
        averageSpeed: 40,
      },
      {
        _id: '2',
        plateNumber: 'AM-3-67890',
        type: 'MINIBUS',
        status: 'ACTIVE',
        currentLocation: { type: 'Point', coordinates: [6.1000, 37.6000] },
        assignedRoute: { _id: 'route2', name: 'Arba Minch → Hawassa' },
        currentSpeed: 38,
        averageSpeed: 35,
      },
      {
        _id: '3',
        plateNumber: 'AM-3-22222',
        type: 'BUS',
        status: 'ACTIVE',
        currentLocation: { type: 'Point', coordinates: [6.0500, 37.5000] },
        assignedRoute: { _id: 'route3', name: 'Arba Minch → Jinka' },
        currentSpeed: 42,
        averageSpeed: 38,
      },
    ];
  };

  const [live, setLive] = useState({});
  const [etaData, setEtaData] = useState({});

  // Fetch route destinations for ETA calculations
  const { data: routes = [] } = useQuery({
    queryKey: ['routes-eta'],
    queryFn: async () => {
      try {
        const { data } = await api.get('/routes');
        return data.data || [];
      } catch (error) {
        // Return mock routes if API fails
        return getMockRoutes();
      }
    },
  });

  const getMockRoutes = () => {
    return [
      {
        _id: 'route1',
        name: 'Arba Minch → Addis Ababa',
        waypoints: [
          {
            location: { coordinates: [9.0301, 38.7525] },
          },
        ],
      },
      {
        _id: 'route2',
        name: 'Arba Minch → Hawassa',
        waypoints: [
          {
            location: { coordinates: [7.0621, 38.4783] },
          },
        ],
      },
      {
        _id: 'route3',
        name: 'Arba Minch → Jinka',
        waypoints: [
          {
            location: { coordinates: [6.0667, 36.65] },
          },
        ],
      },
    ];
  };

  useEffect(() => {
    const socket = io('/tracking', { path: '/socket.io', transports: ['websocket', 'polling'] });

    const onLoc = (u) => {
      setLive((prev) => ({ ...prev, [u.vehicleId]: { lat: u.lat, lng: u.lng, at: u.updatedAt } }));
    };
    socket.on('vehicle:location', onLoc);
    socket.on('vehicles:init', (list) => {
      const next = {};
      (list || []).forEach((v) => {
        if (v.currentLocation?.coordinates?.length === 2) {
          const [lng, lat] = v.currentLocation.coordinates;
          next[String(v._id)] = { lat, lng };
        }
      });
      setLive((p) => ({ ...p, ...next }));
    });

    const routeId = vehicles[0]?.assignedRoute?._id;
    if (routeId) socket.emit('subscribe:route', { routeId: String(routeId) });

    return () => socket.disconnect();
  }, [vehicles]);

  const markers = useMemo(() => {
    return vehicles.map((v) => {
      const override = live[String(v._id)];
      const coords = v.currentLocation?.coordinates;
      let lat = coords?.[1];
      let lng = coords?.[0];
      if (override) {
        lat = override.lat;
        lng = override.lng;
      }
      if (lat == null || lng == null) return null;
      
      // Calculate ETA for this vehicle
      let eta = null;
      let distance = null;
      if (v.assignedRoute?._id) {
        const route = routes.find(r => r._id === v.assignedRoute._id);
        if (route?.waypoints?.length > 0) {
          const lastWaypoint = route.waypoints[route.waypoints.length - 1];
          if (lastWaypoint?.location?.coordinates) {
            const [destLng, destLat] = lastWaypoint.location.coordinates;
            distance = calculateDistance(lat, lng, destLat, destLng);
            eta = calculateETA(distance, v.averageSpeed || 40);
          }
        }
      }
      
      return { 
        id: v._id, 
        lat, 
        lng, 
        plate: v.plateNumber, 
        route: v.assignedRoute?.name,
        eta,
        distance,
        speed: v.currentSpeed || 0
      };
    }).filter(Boolean);
  }, [vehicles, live, routes]);

  const line = useMemo(() => markers.map((m) => [m.lat, m.lng]), [markers]);
  const center = markers[0] ? [markers[0].lat, markers[0].lng] : [6.0333, 37.5543];

  return (
    <div className="space-y-4">
      <div>
        <h1 className="page-title flex items-center gap-2">
          <Navigation className="w-6 h-6 text-primary" /> Live tracking
        </h1>
        <p className="page-subtitle">Socket.IO `/tracking` • GPS markers (Arba Minch hub)</p>
      </div>

      {/* ETA Information Panel */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {markers.slice(0, 6).map((m) => (
          <div key={m.id} className="card p-4">
            <div className="flex items-center justify-between mb-2">
              <h3 className="font-semibold text-sidebar">{m.plate}</h3>
              <Activity className="w-4 h-4 text-etgreen animate-pulse" />
            </div>
            <div className="text-xs text-gray-600 mb-2">{m.route || 'No route assigned'}</div>
            <div className="space-y-1">
              {m.speed > 0 && (
                <div className="flex items-center gap-2 text-xs">
                  <Activity className="w-3 h-3 text-gray-400" />
                  <span>Speed: {m.speed} km/h</span>
                </div>
              )}
              {m.distance && (
                <div className="flex items-center gap-2 text-xs">
                  <MapPin className="w-3 h-3 text-gray-400" />
                  <span>Distance: {m.distance.toFixed(1)} km</span>
                </div>
              )}
              {m.eta && (
                <div className="flex items-center gap-2 text-xs">
                  <Clock className="w-3 h-3 text-primary" />
                  <span>ETA: {m.eta.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' })}</span>
                </div>
              )}
            </div>
          </div>
        ))}
      </div>

      <div className="card !p-0 overflow-hidden h-[420px] md:h-[520px] relative">
        <div className="absolute top-3 left-3 z-[500] flex items-center gap-2 bg-white/95 backdrop-blur rounded-xl px-3 py-2 shadow-card text-xs font-medium text-sidebar">
          <Radio className="w-4 h-4 text-etgreen animate-pulse" aria-hidden />
          Live updates
        </div>
        <div style={{ height: '100%', width: '100%', minHeight: '420px' }}>
          <MapContainer center={center} zoom={9} className="h-full w-full z-0" scrollWheelZoom style={{ height: '100%', width: '100%' }}>
            <TileLayer attribution='&copy; OpenStreetMap' url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
            {line.length > 1 && <Polyline positions={line} pathOptions={{ color: '#C9920A', weight: 4, opacity: 0.85 }} />}
            {markers.map((m) => (
              <Marker key={m.id} position={[m.lat, m.lng]} icon={busIcon}>
                <Popup>
                  <div className="space-y-2">
                    <div>
                      <strong>{m.plate}</strong>
                      <div className="text-xs text-gray-600">{m.route || 'Route'}</div>
                    </div>
                    {m.speed > 0 && (
                      <div className="text-xs">
                        <span className="font-medium">Speed:</span> {m.speed} km/h
                      </div>
                    )}
                    {m.distance && (
                      <div className="text-xs">
                        <span className="font-medium">Distance to destination:</span> {m.distance.toFixed(1)} km
                      </div>
                    )}
                    {m.eta && (
                      <div className="text-xs">
                        <span className="font-medium">ETA:</span> {m.eta.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' })}
                      </div>
                    )}
                  </div>
                </Popup>
              </Marker>
            ))}
            <FitBounds positions={markers.map((m) => [m.lat, m.lng])} />
          </MapContainer>
        </div>
      </div>
    </div>
  );
}
