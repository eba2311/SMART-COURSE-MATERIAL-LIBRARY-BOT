import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import api from '../../lib/axios';
import { Search, Phone, Star, MapPin, CreditCard, Plus, Edit, Calendar, Award, TrendingUp, Filter, Download, FileText, Activity, Shield, Clock } from 'lucide-react';

const statusMap = { ACTIVE: 'badge-success', ON_LEAVE: 'badge-warning', SUSPENDED: 'badge-danger', INACTIVE: 'badge-gray' };

export default function Drivers() {
  const qc = useQueryClient();
  const [search, setSearch] = useState('');
  const [filterStatus, setFilterStatus] = useState('');
  const [viewMode, setViewMode] = useState('cards'); // cards, table, performance
  const [selectedDriver, setSelectedDriver] = useState(null);
  const [showModal, setShowModal] = useState(false);
  const [activeTab, setActiveTab] = useState('profiles'); // profiles, performance, documents, schedule

  const { data: drivers = [], isLoading } = useQuery({
    queryKey: ['drivers'],
    queryFn: async () => {
      const { data } = await api.get('/drivers', { params: { limit: 100 } });
      return data.data || [];
    },
  });

  const { data: driverPerformance = [] } = useQuery({
    queryKey: ['driver-performance'],
    queryFn: async () => {
      const { data } = await api.get('/drivers/performance');
      return data.data || [];
    },
    enabled: activeTab === 'performance',
  });

  const { data: driverSchedule = [] } = useQuery({
    queryKey: ['driver-schedule', selectedDriver?._id],
    queryFn: async () => {
      const { data } = await api.get(`/drivers/${selectedDriver?._id}/schedule`);
      return data.data || [];
    },
    enabled: !!selectedDriver && activeTab === 'schedule',
  });

  const filtered = drivers.filter((d) => {
    const name = d.user?.name || '';
    const q = search.toLowerCase();
    return !q || name.toLowerCase().includes(q) || (d.licenseNumber || '').toLowerCase().includes(q);
  });

  return (
    <div className="space-y-5">
      <div className="section-header">
        <div>
          <h1 className="page-title">Drivers</h1>
          <p className="page-subtitle">Driver profiles linked to users — ሹፌሮች</p>
        </div>
        <div className="flex items-center gap-2">
          <button onClick={() => setShowModal(true)} className="btn-primary flex items-center gap-2">
            <Plus className="w-4 h-4" /> Add Driver
          </button>
          <button className="btn-secondary flex items-center gap-2">
            <Download className="w-4 h-4" /> Export
          </button>
        </div>
      </div>

      {/* Tab Navigation */}
      <div className="flex gap-2 border-b border-gray-200">
        {[
          { id: 'profiles', label: 'Profiles', icon: Shield },
          { id: 'performance', label: 'Performance', icon: TrendingUp },
          { id: 'documents', label: 'Documents', icon: FileText },
          { id: 'schedule', label: 'Schedule', icon: Calendar },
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

      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        {['ACTIVE', 'ON_LEAVE', 'SUSPENDED', 'INACTIVE'].map((st) => (
          <div key={st} className="card !p-4 text-center">
            <p className="text-2xl font-bold text-sidebar">{drivers.filter((d) => d.status === st).length}</p>
            <p className="text-xs text-gray-500 mt-1">{st.replace('_', ' ')}</p>
          </div>
        ))}
      </div>

      <div className="flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
          <input type="text" placeholder="Search drivers..." value={search} onChange={(e) => setSearch(e.target.value)} className="input pl-9" />
        </div>
        <select value={filterStatus} onChange={(e) => setFilterStatus(e.target.value)} className="input w-full sm:w-44">
          <option value="">All Status</option>
          <option value="ACTIVE">Active</option>
          <option value="ON_LEAVE">On Leave</option>
          <option value="SUSPENDED">Suspended</option>
          <option value="INACTIVE">Inactive</option>
        </select>
      </div>

      {isLoading && <p className="text-sm text-gray-500">Loading…</p>}

      {activeTab === 'performance' && (
        <div className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {driverPerformance.slice(0, 6).map((perf) => (
              <div key={perf.driverId} className="card p-4">
                <div className="flex items-center gap-3 mb-3">
                  <div className="w-10 h-10 rounded-full bg-primary/10 flex items-center justify-center text-primary font-bold">
                    {perf.name[0]}
                  </div>
                  <div>
                    <p className="font-semibold">{perf.name}</p>
                    <p className="text-xs text-gray-500">{perf.licenseNumber}</p>
                  </div>
                </div>
                <div className="space-y-2 text-sm">
                  <div className="flex justify-between">
                    <span className="text-gray-500">Rating</span>
                    <div className="flex items-center gap-1">
                      <Star className="w-4 h-4 text-gold" />
                      <span className="font-medium">{perf.rating}/5</span>
                    </div>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-500">Total Trips</span>
                    <span className="font-medium">{perf.totalTrips}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-500">Revenue</span>
                    <span className="font-medium">{perf.totalRevenue} ETB</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-500">On-time Rate</span>
                    <span className="font-medium">{perf.onTimeRate}%</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {activeTab === 'schedule' && selectedDriver && (
        <div className="card">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-semibold">Driver Schedule - {selectedDriver.user?.name}</h3>
            <button className="btn-secondary text-sm">
              <Calendar className="w-4 h-4" />
              View Calendar
            </button>
          </div>
          <div className="space-y-3">
            {driverSchedule.length === 0 ? (
              <p className="text-center text-gray-500 py-8">No upcoming schedules</p>
            ) : (
              driverSchedule.map((schedule) => (
                <div key={schedule._id} className="flex items-center justify-between p-3 border rounded-lg">
                  <div className="flex items-center gap-3">
                    <Clock className="w-5 h-5 text-primary" />
                    <div>
                      <p className="font-medium">{schedule.route?.name}</p>
                      <p className="text-xs text-gray-500">{schedule.departureTime} • {schedule.vehicle?.plateNumber}</p>
                    </div>
                  </div>
                  <span className={`badge-${schedule.status === 'SCHEDULED' ? 'success' : 'warning'}`}>
                    {schedule.status}
                  </span>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {activeTab === 'profiles' && (
        <>
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {filtered.map((d) => {
          const name = d.user?.name || '—';
          const phone = d.user?.phone || '—';
          return (
            <div key={d._id} className="card space-y-3 animate-fade-in">
              <div className="flex items-start justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-primary to-primary-300 flex items-center justify-center text-white font-bold text-lg">
                    {name[0] || '?'}
                  </div>
                  <div>
                    <p className="font-semibold text-sidebar">{name}</p>
                    <p className="text-xs text-gray-400">
                      {d.licenseNumber} • Class {d.licenseClass}
                    </p>
                  </div>
                </div>
                <span className={statusMap[d.status] || 'badge-gray'}>{d.status.replace('_', ' ')}</span>
              </div>
              <div className="grid grid-cols-2 gap-2 text-sm">
                <div className="flex items-center gap-1.5 text-gray-500">
                  <Phone className="w-3.5 h-3.5" />
                  {phone}
                </div>
                <div className="flex items-center gap-1.5 text-gray-500">
                  <Star className="w-3.5 h-3.5 text-gold" />
                  {d.rating}/5 ({d.totalTrips} trips)
                </div>
                <div className="flex items-center gap-1.5 text-gray-500 col-span-2">
                  <MapPin className="w-3.5 h-3.5" />
                  {d.assignedRoute?.name || '—'}
                </div>
                <div className="flex items-center gap-1.5 text-gray-500">
                  <CreditCard className="w-3.5 h-3.5" />
                  {Number(d.salary || 0).toLocaleString()} ETB/mo
                </div>
              </div>
            </div>
          );
        })}
      </div>
      </>
      )}
    </div>
  );
}
