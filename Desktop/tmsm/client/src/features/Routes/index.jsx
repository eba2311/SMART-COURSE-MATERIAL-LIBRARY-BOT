import { useMemo, useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import api from '../../lib/axios';
import { useAuthStore } from '../../hooks/useAuthStore';
import toast from 'react-hot-toast';
import { MapPin, Search, ArrowRight, Plus, Route, TrendingUp, Clock, DollarSign, Activity, Filter, Download, Edit, Trash2, BarChart3, Map } from 'lucide-react';

const point = (lng, lat) => ({ type: 'Point', coordinates: [lng, lat] });

export default function Routes_() {
  const qc = useQueryClient();
  const { user } = useAuthStore();
  const canCreate = ['SUPER_ADMIN', 'OPERATOR'].includes(user?.role);
  const [search, setSearch] = useState('');
  const [filter, setFilter] = useState('');
  const [sortBy, setSortBy] = useState('name'); // name, distance, duration, fare, popularity
  const [viewMode, setViewMode] = useState('cards'); // cards, map, list
  const [showModal, setShowModal] = useState(false);
  const [selectedRoute, setSelectedRoute] = useState(null);
  const [activeTab, setActiveTab] = useState('routes'); // routes, optimization, analytics
  const [form, setForm] = useState({
    name: '',
    code: '',
    distance: 100,
    estimatedDuration: 120,
    baseFare: 150,
    isIntercity: true,
    stops: [],
    transportType: ['BUS'],
  });

  const { data: routes = [], isLoading } = useQuery({
    queryKey: ['routes'],
    queryFn: async () => {
      const { data } = await api.get('/routes', { params: { status: 'ACTIVE' } });
      return data.data || [];
    },
  });

  const { data: routeAnalytics = [] } = useQuery({
    queryKey: ['route-analytics'],
    queryFn: async () => {
      const { data } = await api.get('/routes/analytics');
      return data.data || [];
    },
    enabled: activeTab === 'analytics',
  });

  const { data: routeOptimization = [] } = useQuery({
    queryKey: ['route-optimization'],
    queryFn: async () => {
      const { data } = await api.get('/routes/optimization');
      return data.data || [];
    },
    enabled: activeTab === 'optimization',
  });

  const createMut = useMutation({
    mutationFn: () =>
      api.post('/routes', {
        name: form.name,
        code: form.code.toUpperCase().replace(/\s+/g, ''),
        distance: Number(form.distance),
        estimatedDuration: Number(form.estimatedDuration),
        baseFare: Number(form.baseFare),
        isIntercity: form.isIntercity,
        origin: { name: 'Arba Minch', coordinates: point(37.5543, 6.0333) },
        destination: { name: 'Destination', coordinates: point(38.75, 8.5) },
        transportType: ['BUS'],
        status: 'ACTIVE',
      }),
    onSuccess: () => {
      toast.success('Route created');
      qc.invalidateQueries({ queryKey: ['routes'] });
      setShowModal(false);
    },
    onError: (e) => toast.error(e.response?.data?.message || 'Failed'),
  });

  const filtered = useMemo(() => {
    return routes.filter((r) => {
      const q = search.toLowerCase();
      const matchSearch = !q || r.name.toLowerCase().includes(q) || (r.code || '').toLowerCase().includes(q);
      const matchFilter = !filter || (filter === 'INTERCITY' ? r.isIntercity : !r.isIntercity);
      return matchSearch && matchFilter;
    });
  }, [routes, search, filter]);

  return (
    <div className="space-y-5">
      <div className="section-header flex-wrap gap-3">
        <div>
          <h1 className="page-title">Routes</h1>
          <p className="page-subtitle">Corridors from Arba Minch — መስመሮች</p>
        </div>
        <div className="flex items-center gap-2">
          {canCreate && (
            <button type="button" className="btn-primary flex items-center gap-2" onClick={() => setShowModal(true)}>
              <Plus className="w-4 h-4" /> Add route
            </button>
          )}
          <button className="btn-secondary flex items-center gap-2">
            <Download className="w-4 h-4" /> Export
          </button>
        </div>
      </div>

      {/* Tab Navigation */}
      <div className="flex gap-2 border-b border-gray-200">
        {[
          { id: 'routes', label: 'Routes', icon: Route },
          { id: 'optimization', label: 'Optimization', icon: TrendingUp },
          { id: 'analytics', label: 'Analytics', icon: BarChart3 },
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

      <div className="flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
          <input type="text" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search routes..." className="input pl-9" />
        </div>
        <select value={filter} onChange={(e) => setFilter(e.target.value)} className="input w-full sm:w-44">
          <option value="">All Routes</option>
          <option value="INTERCITY">Intercity</option>
          <option value="CITY">City Routes</option>
        </select>
        <select value={sortBy} onChange={(e) => setSortBy(e.target.value)} className="input w-full sm:w-44">
          <option value="name">Sort by Name</option>
          <option value="distance">Sort by Distance</option>
          <option value="duration">Sort by Duration</option>
          <option value="fare">Sort by Fare</option>
        </select>
      </div>

      {isLoading && <p className="text-sm text-gray-500">Loading…</p>}

      {activeTab === 'optimization' && (
        <div className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {routeOptimization.slice(0, 6).map((opt) => (
              <div key={opt.routeId} className="card p-4">
                <div className="flex items-center gap-2 mb-3">
                  <TrendingUp className="w-5 h-5 text-primary" />
                  <span className="font-semibold">{opt.routeName}</span>
                </div>
                <div className="space-y-2 text-sm">
                  <div className="flex justify-between">
                    <span className="text-gray-500">Efficiency</span>
                    <span className="font-medium text-green-600">{opt.efficiency}%</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-500">Savings</span>
                    <span className="font-medium">{opt.savings} ETB/trip</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-500">Time Saved</span>
                    <span className="font-medium">{opt.timeSaved} min</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-500">Recommendation</span>
                    <span className="font-medium text-primary">{opt.recommendation}</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {activeTab === 'analytics' && (
        <div className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="card p-4">
              <div className="flex items-center gap-2 mb-2">
                <Activity className="w-5 h-5 text-primary" />
                <span className="font-semibold">Total Routes</span>
              </div>
              <p className="text-2xl font-bold">{routes.length}</p>
            </div>
            <div className="card p-4">
              <div className="flex items-center gap-2 mb-2">
                <Clock className="w-5 h-5 text-primary" />
                <span className="font-semibold">Avg Duration</span>
              </div>
              <p className="text-2xl font-bold">
                {Math.round(routes.reduce((sum, r) => sum + r.estimatedDuration, 0) / routes.length)} min
              </p>
            </div>
            <div className="card p-4">
              <div className="flex items-center gap-2 mb-2">
                <DollarSign className="w-5 h-5 text-primary" />
                <span className="font-semibold">Avg Fare</span>
              </div>
              <p className="text-2xl font-bold">
                {Math.round(routes.reduce((sum, r) => sum + r.baseFare, 0) / routes.length)} ETB
              </p>
            </div>
            <div className="card p-4">
              <div className="flex items-center gap-2 mb-2">
                <Route className="w-5 h-5 text-primary" />
                <span className="font-semibold">Total Distance</span>
              </div>
              <p className="text-2xl font-bold">
                {routes.reduce((sum, r) => sum + r.distance, 0)} km
              </p>
            </div>
          </div>
          <div className="card p-4">
            <h3 className="font-semibold mb-4">Route Performance</h3>
            <div className="space-y-3">
              {routeAnalytics.slice(0, 5).map((analytics) => (
                <div key={analytics.routeId} className="flex items-center justify-between p-3 border rounded-lg">
                  <div>
                    <p className="font-medium">{analytics.routeName}</p>
                    <p className="text-xs text-gray-500">{analytics.totalTrips} trips • {analytics.totalRevenue} ETB revenue</p>
                  </div>
                  <div className="text-right">
                    <p className="font-bold text-green-600">{analytics.utilization}% utilization</p>
                    <p className="text-xs text-gray-500">{analytics.onTimeRate}% on-time</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {activeTab === 'routes' && (
        <>
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {filtered.map((r) => (
          <div key={r._id} className="card space-y-3 animate-fade-in">
            <div className="flex items-start justify-between">
              <span className="badge-info text-[10px]">{r.code}</span>
              <span className={r.isIntercity ? 'badge-success' : 'badge-warning'}>{r.isIntercity ? 'Intercity' : 'City'}</span>
            </div>
            <h3 className="font-semibold text-sidebar flex items-center gap-2">
              <MapPin className="w-4 h-4 text-primary flex-shrink-0" />
              {r.name}
            </h3>
            <div className="grid grid-cols-3 gap-2 text-center bg-surface rounded-xl p-2.5">
              <div>
                <p className="text-xs text-gray-400">Distance</p>
                <p className="font-bold text-sm text-sidebar">{r.distance} km</p>
              </div>
              <div>
                <p className="text-xs text-gray-400">Duration</p>
                <p className="font-bold text-sm text-sidebar">
                  {Math.floor(r.estimatedDuration / 60)}h {r.estimatedDuration % 60}m
                </p>
              </div>
              <div>
                <p className="text-xs text-gray-400">Fare</p>
                <p className="font-bold text-sm text-gold-dark">{r.baseFare} ETB</p>
              </div>
            </div>
            {Array.isArray(r.stops) && r.stops.length > 0 && (
              <div className="flex flex-wrap gap-1">
                {r.stops.map((s, i) => (
                  <span key={i} className="text-[10px] bg-gray-100 text-gray-500 px-2 py-0.5 rounded-full">
                    {s.name}
                  </span>
                ))}
              </div>
            )}
            <div className="flex gap-1 flex-wrap">
              {(r.transportType || []).map((t) => (
                <span key={t} className="badge-gray text-[10px]">
                  {t}
                </span>
              ))}
            </div>
            <div className="flex gap-2 pt-2 border-t border-gray-50">
              <button type="button" className="btn-primary flex-1 !py-1.5 text-xs">
                <ArrowRight className="w-3 h-3 inline mr-1" />
                Schedules
              </button>
            </div>
          </div>
        ))}
      </div>
      </>
      )}

      {showModal && canCreate && (
        <div className="fixed inset-0 bg-black/40 z-50 flex items-center justify-center p-4" onClick={() => setShowModal(false)} role="presentation">
          <div className="bg-white rounded-2xl shadow-2xl w-full max-w-md p-6 space-y-3" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal>
            <h2 className="text-lg font-bold text-sidebar">New route</h2>
            <p className="text-xs text-gray-500">Origin defaults to Arba Minch; edit later via API if needed.</p>
            <input className="input" placeholder="Display name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
            <input className="input" placeholder="Code e.g. AM-XX" value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} />
            <div className="grid grid-cols-3 gap-2">
              <input type="number" className="input" placeholder="km" value={form.distance} onChange={(e) => setForm({ ...form, distance: e.target.value })} />
              <input
                type="number"
                className="input"
                placeholder="Min"
                value={form.estimatedDuration}
                onChange={(e) => setForm({ ...form, estimatedDuration: e.target.value })}
              />
              <input type="number" className="input" placeholder="ETB" value={form.baseFare} onChange={(e) => setForm({ ...form, baseFare: e.target.value })} />
            </div>
            <label className="flex items-center gap-2 text-sm text-gray-600">
              <input type="checkbox" checked={form.isIntercity} onChange={(e) => setForm({ ...form, isIntercity: e.target.checked })} />
              Intercity route
            </label>
            <div className="flex gap-2 pt-2">
              <button type="button" className="btn-secondary flex-1" onClick={() => setShowModal(false)}>
                Cancel
              </button>
              <button type="button" className="btn-primary flex-1" disabled={createMut.isPending || !form.name || !form.code} onClick={() => createMut.mutate()}>
                Save
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
