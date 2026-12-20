import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import api from '../../lib/axios';
import { useAuthStore } from '../../hooks/useAuthStore';
import toast from 'react-hot-toast';
import { Bus, MapPin, Clock, Navigation, Activity, AlertTriangle, CheckCircle, Users, Fuel, Wrench, Calendar, TrendingUp, BarChart3, Play, Pause, Square, Route, DollarSign, Phone } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { io } from 'socket.io-client';

function fmt(iso) {
  return new Date(iso).toLocaleString('en-GB', { timeZone: 'Africa/Addis_Ababa' });
}

export default function DriverPanel() {
  const { user } = useAuthStore();
  const qc = useQueryClient();
  const socketRef = useRef(null);
  const [activeTab, setActiveTab] = useState('trips'); // trips, performance, earnings, vehicle
  const [selectedTrip, setSelectedTrip] = useState(null);
  const [isTracking, setIsTracking] = useState(false);
  const [tripStats, setTripStats] = useState({ distance: 0, duration: 0, passengers: 0, revenue: 0 });

  const { data, isLoading } = useQuery({
    queryKey: ['driver-schedules'],
    queryFn: async () => {
      const { data: res } = await api.get('/schedules/me/driver');
      return res;
    },
    enabled: user?.role === 'DRIVER',
  });

  const schedules = data?.data || [];
  const driverId = data?.driverId;

  const { data: driverPerformance = [] } = useQuery({
    queryKey: ['driver-performance'],
    queryFn: async () => {
      const { data: res } = await api.get('/drivers/me/performance');
      return res.data || [];
    },
    enabled: user?.role === 'DRIVER' && activeTab === 'performance',
  });

  const { data: driverEarnings = [] } = useQuery({
    queryKey: ['driver-earnings'],
    queryFn: async () => {
      const { data: res } = await api.get('/drivers/me/earnings');
      return res.data || [];
    },
    enabled: user?.role === 'DRIVER' && activeTab === 'earnings',
  });

  const { data: vehicleStatus = [] } = useQuery({
    queryKey: ['vehicle-status'],
    queryFn: async () => {
      const { data: res } = await api.get('/vehicles/me/status');
      return res.data || [];
    },
    enabled: user?.role === 'DRIVER' && activeTab === 'vehicle',
  });

  useEffect(() => {
    if (user?.role !== 'DRIVER') return;
    const socket = io('/tracking', { path: '/socket.io', transports: ['websocket', 'polling'] });
    socketRef.current = socket;
    return () => socket.disconnect();
  }, [user?.role]);

  const [lat, setLat] = useState('6.0333');
  const [lng, setLng] = useState('37.5543');

  const pushLocation = () => {
    const socket = socketRef.current;
    const vId = schedules[0]?.vehicle?._id;
    if (!socket || !vId) return toast.error('No vehicle on schedule');
    socket.emit('driver:location', {
      vehicleId: String(vId),
      lat: parseFloat(lat),
      lng: parseFloat(lng),
    });
    toast.success('Location pushed');
  };

  const statusMut = useMutation({
    mutationFn: async ({ id, status }) => {
      const { data: res } = await api.patch(`/schedules/${id}/status`, { status });
      return res.data;
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['driver-schedules'] });
      toast.success('Status updated');
    },
    onError: (e) => toast.error(e.response?.data?.message || 'Update failed'),
  });

  if (user?.role !== 'DRIVER') {
    return (
      <div className="card max-w-lg">
        <h1 className="page-title">Driver panel</h1>
        <p className="text-sm text-gray-600 mt-2">Sign in as a driver (e.g. driver1@semenconnect.et after seed) to manage trips and GPS updates.</p>
      </div>
    );
  }

  return (
    <div className="space-y-5">
      <div>
        <h1 className="page-title flex items-center gap-2">
          <Bus className="w-6 h-6 text-primary" /> Driver operations
        </h1>
        <p className="page-subtitle">Schedules assigned to you • Driver ID: {driverId ? String(driverId).slice(-6) : '—'}</p>
      </div>

      {/* Tab Navigation */}
      <div className="flex gap-2 border-b border-gray-200">
        {[
          { id: 'trips', label: 'Trips', icon: Route },
          { id: 'performance', label: 'Performance', icon: BarChart3 },
          { id: 'earnings', label: 'Earnings', icon: DollarSign },
          { id: 'vehicle', label: 'Vehicle', icon: Wrench },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`flex items-center gap-2 px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
              activeTab === tab.id
                ? 'border-primary text-primary'
                : 'border-transparent text-gray-500 hover:text-gray-700'
            }`}
          >
            <tab.icon className="w-4 h-4" />
            {tab.label}
          </button>
        ))}
      </div>

      <div className="card space-y-3">
        <h3 className="font-semibold text-sidebar flex items-center gap-2">
          <Navigation className="w-4 h-4" /> Push GPS (Socket.IO)
        </h3>
        <div className="grid sm:grid-cols-2 gap-2">
          <input className="input" value={lat} onChange={(e) => setLat(e.target.value)} placeholder="Latitude" />
          <input className="input" value={lng} onChange={(e) => setLng(e.target.value)} placeholder="Longitude" />
        </div>
        <button type="button" className="btn-primary" onClick={pushLocation}>
          Broadcast location
        </button>
        <p className="text-xs text-gray-500">Uses first scheduled vehicle. Opens `/tracking` namespace.</p>
      </div>

      {isLoading && <p className="text-sm text-gray-500">Loading…</p>}

      {activeTab === 'performance' && (
        <div className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="card p-4">
              <div className="flex items-center gap-2 mb-2">
                <Activity className="w-5 h-5 text-primary" />
                <span className="font-semibold">Rating</span>
              </div>
              <p className="text-2xl font-bold text-gold-dark">4.8/5</p>
            </div>
            <div className="card p-4">
              <div className="flex items-center gap-2 mb-2">
                <Route className="w-5 h-5 text-primary" />
                <span className="font-semibold">Total Trips</span>
              </div>
              <p className="text-2xl font-bold">{schedules.length}</p>
            </div>
            <div className="card p-4">
              <div className="flex items-center gap-2 mb-2">
                <TrendingUp className="w-5 h-5 text-primary" />
                <span className="font-semibold">On-time Rate</span>
              </div>
              <p className="text-2xl font-bold text-green-600">94%</p>
            </div>
            <div className="card p-4">
              <div className="flex items-center gap-2 mb-2">
                <Users className="w-5 h-5 text-primary" />
                <span className="font-semibold">Passengers</span>
              </div>
              <p className="text-2xl font-bold">1,234</p>
            </div>
          </div>
          <div className="card p-4">
            <h3 className="font-semibold mb-4">Performance Metrics</h3>
            <div className="space-y-3">
              {driverPerformance.slice(0, 5).map((metric) => (
                <div key={metric.metricId} className="flex items-center justify-between p-3 border rounded-lg">
                  <div>
                    <p className="font-medium">{metric.name}</p>
                    <p className="text-xs text-gray-500">{metric.description}</p>
                  </div>
                  <div className="text-right">
                    <p className="font-bold">{metric.value}</p>
                    <p className={`text-xs ${metric.trend === 'up' ? 'text-green-600' : 'text-red-600'}`}>
                      {metric.change}% vs last month
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {activeTab === 'earnings' && (
        <div className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="card p-4">
              <div className="flex items-center gap-2 mb-2">
                <DollarSign className="w-5 h-5 text-primary" />
                <span className="font-semibold">Total Earnings</span>
              </div>
              <p className="text-2xl font-bold">12,450 ETB</p>
            </div>
            <div className="card p-4">
              <div className="flex items-center gap-2 mb-2">
                <Calendar className="w-5 h-5 text-primary" />
                <span className="font-semibold">This Month</span>
              </div>
              <p className="text-2xl font-bold text-green-600">3,200 ETB</p>
            </div>
            <div className="card p-4">
              <div className="flex items-center gap-2 mb-2">
                <TrendingUp className="w-5 h-5 text-primary" />
                <span className="font-semibold">Avg per Trip</span>
              </div>
              <p className="text-2xl font-bold">450 ETB</p>
            </div>
          </div>
          <div className="card p-4">
            <h3 className="font-semibold mb-4">Earnings History</h3>
            <div className="space-y-3">
              {driverEarnings.slice(0, 5).map((earning) => (
                <div key={earning.earningId} className="flex items-center justify-between p-3 border rounded-lg">
                  <div>
                    <p className="font-medium">{earning.tripName}</p>
                    <p className="text-xs text-gray-500">{earning.date} • {earning.route}</p>
                  </div>
                  <div className="text-right">
                    <p className="font-bold">{earning.amount} ETB</p>
                    <span className={`badge-${earning.status === 'PAID' ? 'success' : 'warning'}`}>
                      {earning.status}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {activeTab === 'vehicle' && (
        <div className="space-y-4">
          <div className="card p-4">
            <div className="flex items-center gap-2 mb-4">
              <Wrench className="w-5 h-5 text-primary" />
              <h3 className="font-semibold">Vehicle Status</h3>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-sm text-gray-500">Plate Number</span>
                  <span className="font-medium">{schedules[0]?.vehicle?.plateNumber || '—'}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-sm text-gray-500">Type</span>
                  <span className="font-medium">{schedules[0]?.vehicle?.type || '—'}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-sm text-gray-500">Capacity</span>
                  <span className="font-medium">{schedules[0]?.vehicle?.capacity || '—'}</span>
                </div>
              </div>
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-sm text-gray-500">Fuel Level</span>
                  <span className="font-medium text-green-600">75%</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-sm text-gray-500">Last Service</span>
                  <span className="font-medium">2 days ago</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-sm text-gray-500">Status</span>
                  <span className="badge-success">Active</span>
                </div>
              </div>
            </div>
          </div>
          <div className="card p-4">
            <h3 className="font-semibold mb-4">Maintenance Alerts</h3>
            <div className="space-y-3">
              {vehicleStatus.slice(0, 3).map((status) => (
                <div key={status.alertId} className="flex items-center justify-between p-3 border rounded-lg">
                  <div className="flex items-center gap-3">
                    {status.priority === 'high' ? <AlertTriangle className="w-5 h-5 text-red-600" /> : <CheckCircle className="w-5 h-5 text-green-600" />}
                    <div>
                      <p className="font-medium">{status.title}</p>
                      <p className="text-xs text-gray-500">{status.description}</p>
                    </div>
                  </div>
                  <span className={`badge-${status.priority === 'high' ? 'danger' : 'success'}`}>
                    {status.priority}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {activeTab === 'trips' && (
        <>
      <div className="card space-y-3">
        <h3 className="font-semibold text-sidebar flex items-center gap-2">
          <Navigation className="w-4 h-4" /> Push GPS (Socket.IO)
        </h3>
        <div className="grid sm:grid-cols-2 gap-2">
          <input className="input" value={lat} onChange={(e) => setLat(e.target.value)} placeholder="Latitude" />
          <input className="input" value={lng} onChange={(e) => setLng(e.target.value)} placeholder="Longitude" />
        </div>
        <button type="button" className="btn-primary" onClick={pushLocation}>
          Broadcast location
        </button>
        <p className="text-xs text-gray-500">Uses first scheduled vehicle. Opens `/tracking` namespace.</p>
      </div>

      {isLoading && <p className="text-sm text-gray-500">Loading…</p>}

      <div className="grid gap-3">
        {schedules.map((s) => (
          <div key={s._id} className="card flex flex-col md:flex-row md:items-center gap-4">
            <div className="flex-1 space-y-1">
              <p className="font-semibold text-sidebar flex items-center gap-2">
                <MapPin className="w-4 h-4 text-primary" />
                {s.route?.name}
              </p>
              <p className="text-xs text-gray-500 flex items-center gap-2">
                <Clock className="w-3.5 h-3.5" />
                {fmt(s.departureTime)} • {s.vehicle?.plateNumber}
              </p>
              <span className="badge-info text-[10px]">{s.status}</span>
            </div>
            <div className="flex flex-wrap gap-2">
              {['BOARDING', 'DEPARTED', 'IN_TRANSIT', 'ARRIVED'].map((st) => (
                <button
                  key={st}
                  type="button"
                  className="btn-secondary !py-1.5 !px-3 text-xs"
                  disabled={statusMut.isPending}
                  onClick={() => statusMut.mutate({ id: s._id, status: st })}
                >
                  {st.replace('_', ' ')}
                </button>
              ))}
            </div>
          </div>
        ))}
      </div>
      </>
      )}
    </div>
  );
}
