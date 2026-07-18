import { useMemo } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import api from '../../lib/axios';
import { useAuthStore } from '../../hooks/useAuthStore';
import { Bus, Users, Ticket, TrendingUp, MapPin, Clock, Award, Fuel, Wrench, UsersRound, AlertTriangle, Activity, PlusCircle, Calendar } from 'lucide-react';
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from 'recharts';
import { formatEthiopianDate, formatGregorianET } from '../../lib/ethiopianCalendar';

const COLORS = ['#1B4F8A', '#C9920A', '#2D7D3A', '#B5251A', '#8B5E3C'];

const mockRevenue = [
  { name: 'Mon', revenue: 12400 },
  { name: 'Tue', revenue: 18200 },
  { name: 'Wed', revenue: 14800 },
  { name: 'Thu', revenue: 22100 },
  { name: 'Fri', revenue: 28400 },
  { name: 'Sat', revenue: 32100 },
  { name: 'Sun', revenue: 19700 },
];

export default function Dashboard() {
  const { user } = useAuthStore();
  const canReports = ['SUPER_ADMIN', 'OPERATOR', 'AGENT'].includes(user?.role);

  const { data: overview } = useQuery({
    queryKey: ['reports-overview'],
    queryFn: async () => (await api.get('/reports/overview')).data.data,
    enabled: canReports,
  });

  const { data: topRoutes = [] } = useQuery({
    queryKey: ['reports-routes'],
    queryFn: async () => (await api.get('/reports/routes')).data.data,
    enabled: canReports,
  });

  const { data: fleetAgg = [] } = useQuery({
    queryKey: ['reports-fleet'],
    queryFn: async () => (await api.get('/reports/fleet')).data.data,
    enabled: canReports,
  });

  const fleetPie = useMemo(() => buildFleetPieData(fleetAgg), [fleetAgg]);

  const { data: recentBookingsData } = useQuery({
    queryKey: ['recent-bookings'],
    queryFn: async () => (await api.get('/bookings?limit=5')).data.data,
  });
  const recentBookings = Array.isArray(recentBookingsData) ? recentBookingsData : [];

  const { data: activeSchedulesData } = useQuery({
    queryKey: ['active-schedules'],
    queryFn: async () => (await api.get('/schedules?limit=5&status=SCHEDULED,BOARDING')).data.data,
  });
  const activeSchedules = Array.isArray(activeSchedulesData) ? activeSchedulesData : [];

  // New feature queries for enhanced dashboard
  const { data: fuelAlerts = [] } = useQuery({
    queryKey: ['fuel-alerts'],
    queryFn: async () => (await api.get('/fuel/alerts')).data.data,
    enabled: canReports,
  });

  const { data: maintenanceTasks = [] } = useQuery({
    queryKey: ['maintenance-tasks'],
    queryFn: async () => (await api.get('/maintenance/tasks?limit=5')).data.data,
    enabled: canReports,
  });

  const { data: capacityData = [] } = useQuery({
    queryKey: ['passenger-capacity'],
    queryFn: async () => (await api.get('/capacity/realtime')).data.data,
    enabled: canReports,
  });

  const { data: driverAnalytics = [] } = useQuery({
    queryKey: ['driver-analytics'],
    queryFn: async () => (await api.get('/analytics/drivers?limit=5')).data.data,
    enabled: canReports,
  });

  const stats = [
    {
      label: 'Total Vehicles',
      labelAm: 'ጠቅላላ ተሽከርካሪ',
      value: canReports ? String(overview?.totalVehicles ?? '—') : '—',
      change: canReports ? 'Live DB' : 'Reports role',
      icon: Bus,
      color: 'bg-primary/10 text-primary',
    },
    {
      label: 'Active Drivers',
      labelAm: 'ንቁ ሹፌሮች',
      value: canReports ? String(overview?.totalDrivers ?? '—') : '—',
      change: canReports ? 'Live DB' : '',
      icon: Users,
      color: 'bg-etgreen/10 text-etgreen',
    },
    {
      label: 'Fuel Alerts',
      labelAm: 'ነዳጅ ማስታወቂያ',
      value: canReports ? String(fuelAlerts.length) : '—',
      change: fuelAlerts.length > 0 ? 'Action needed' : 'All good',
      icon: Fuel,
      color: fuelAlerts.length > 0 ? 'bg-red-10 text-red-600' : 'bg-green/10 text-green-600',
    },
    {
      label: 'Maintenance Tasks',
      labelAm: 'እቅድ',
      value: canReports ? String(maintenanceTasks.filter(t => t.status === 'OVERDUE').length || maintenanceTasks.length) : '—',
      change: maintenanceTasks.filter(t => t.status === 'OVERDUE').length > 0 ? 'Overdue tasks' : 'On schedule',
      icon: Wrench,
      color: maintenanceTasks.filter(t => t.status === 'OVERDUE').length > 0 ? 'bg-red-10 text-red-600' : 'bg-blue/10 text-blue-600',
    },
    {
      label: 'Passenger Load',
      labelAm: 'አቅም',
      value: canReports ? capacityData.length > 0 ? `${Math.round(capacityData.reduce((sum, v) => sum + (v.currentPassengers || 0), 0) / capacityData.reduce((sum, v) => sum + (v.capacity || 0), 0) * 100)}%` : '—' : '—',
      change: 'System utilization',
      icon: UsersRound,
      color: 'bg-purple/10 text-purple-600',
    },
    {
      label: 'Driver Rating',
      labelAm: 'ስልቅ ምደባ',
      value: canReports && driverAnalytics.length > 0 ? (driverAnalytics.reduce((sum, d) => sum + (d.avgRating || 0), 0) / driverAnalytics.length).toFixed(1) : '—',
      change: 'Average performance',
      icon: Award,
      color: 'bg-yellow/10 text-yellow-600',
    },
    {
      label: 'Total bookings',
      labelAm: 'ቦታ ማስያዣ',
      value: canReports ? String(overview?.totalBookings ?? '—') : '—',
      change: '',
      icon: Ticket,
      color: 'bg-gold/10 text-gold-dark',
    },
    {
      label: 'Revenue (ETB)',
      labelAm: 'ገቢ (ብር)',
      value: canReports ? Number(overview?.totalRevenue || 0).toLocaleString() : '—',
      change: canReports ? 'Paid tickets' : '',
      icon: TrendingUp,
      color: 'bg-etred/10 text-etred',
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col lg:flex-row lg:items-end lg:justify-between gap-3">
        <div>
          <h1 className="page-title">Dashboard</h1>
          <p className="page-subtitle">Welcome back, {user?.name}. Transport overview for Arba Minch hub.</p>
        </div>
        <div className="flex flex-col lg:items-end gap-3">
          <div className="text-xs text-gray-500 space-y-0.5 lg:text-right">
            <p className="font-amharic text-sidebar">{formatEthiopianDate(new Date())}</p>
            <p>{formatGregorianET(new Date())}</p>
          </div>
          {canReports && (
            <div className="flex gap-2">
              <Link to="/booking" className="btn btn-primary flex items-center gap-2 text-sm py-1.5 px-3">
                <PlusCircle className="w-4 h-4" /> New Booking
              </Link>
            </div>
          )}
        </div>
      </div>

        {!canReports && !['DRIVER'].includes(user?.role) && (
        <div className="rounded-2xl border border-gold/30 bg-gold/5 px-4 py-3 text-sm text-gold-dark">
          Full KPIs and revenue charts require <strong>Operator</strong>, <strong>Super Admin</strong>, or <strong>Agent</strong>. You still have access to operational modules for your role.
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
        {stats.map((s, i) => (
          <div key={i} className="stat-card animate-slide-up" style={{ animationDelay: `${i * 80}ms` }}>
            <div className={`stat-icon ${s.color}`}>
              <s.icon className="w-6 h-6" />
            </div>
            <div>
              <p className="text-xs text-gray-500 font-medium">{s.label}</p>
              <p className="text-xl font-bold text-sidebar">{s.value}</p>
              {s.change && <span className="text-xs font-semibold text-etgreen">{s.change}</span>}
            </div>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <div className="card lg:col-span-2">
          <h3 className="font-semibold text-sidebar mb-4">Weekly revenue sample (ETB)</h3>
          <ResponsiveContainer width="100%" height={260}>
            <AreaChart data={mockRevenue}>
              <defs>
                <linearGradient id="revGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#1B4F8A" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#1B4F8A" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#eee" />
              <XAxis dataKey="name" tick={{ fontSize: 12 }} />
              <YAxis tick={{ fontSize: 12 }} />
              <Tooltip formatter={(v) => `${v.toLocaleString()} ETB`} />
              <Area type="monotone" dataKey="revenue" stroke="#1B4F8A" strokeWidth={2} fill="url(#revGrad)" />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        <div className="card">
          <h3 className="font-semibold text-sidebar mb-4">Fleet by type (DB)</h3>
          <ResponsiveContainer width="100%" height={200}>
            <PieChart>
              <Pie
                data={fleetPie}
                dataKey="value"
                nameKey="name"
                cx="50%"
                cy="50%"
                innerRadius={50}
                outerRadius={80}
                paddingAngle={3}
              >
                {fleetPie.map((_, i) => (
                  <Cell key={i} fill={COLORS[i % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
          <div className="flex flex-wrap gap-2 mt-2 justify-center">
            {fleetPie.map((f, i) => (
              <span key={i} className="flex items-center gap-1 text-[11px] text-gray-600">
                <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: COLORS[i % COLORS.length] }} />
                {f.name}
              </span>
            ))}
          </div>
        </div>
      </div>

      {/* Enhanced Features Dashboard Section */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* Fuel Management Widget */}
        <div className="card">
          <div className="section-header">
            <h3 className="font-semibold text-sidebar flex items-center gap-2">
              <Fuel className="w-4 h-4 text-blue-500" />
              Fuel Management
            </h3>
            <span className="badge-info">
              {fuelAlerts.length} alerts
            </span>
          </div>
          <div className="space-y-3">
            {fuelAlerts.slice(0, 3).map((alert) => (
              <div key={alert._id} className="flex items-center gap-3 p-3 bg-red-50 rounded-lg">
                <AlertTriangle className="w-4 h-4 text-red-500 flex-shrink-0" />
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-red-800 truncate">{alert.type}</p>
                  <p className="text-xs text-red-600">{alert.vehicle?.plateNumber}</p>
                </div>
                <span className="text-xs text-red-500">{alert.severity}</span>
              </div>
            ))}
            {fuelAlerts.length === 0 && (
              <p className="text-sm text-gray-500 text-center py-4">No fuel alerts</p>
            )}
          </div>
        </div>

        {/* Maintenance Widget */}
        <div className="card">
          <div className="section-header">
            <h3 className="font-semibold text-sidebar flex items-center gap-2">
              <Wrench className="w-4 h-4 text-blue-500" />
              Maintenance Tasks
            </h3>
            <span className="badge-warning">
              {maintenanceTasks.filter(t => t.status === 'OVERDUE').length} overdue
            </span>
          </div>
          <div className="space-y-3">
            {maintenanceTasks.slice(0, 3).map((task) => (
              <div key={task._id} className="flex items-center gap-3 p-3 border rounded-lg">
                <Wrench className="w-4 h-4 text-gray-500 flex-shrink-0" />
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium truncate">{task.title}</p>
                  <p className="text-xs text-gray-500">{task.vehicle?.plateNumber}</p>
                </div>
                <span className={`px-2 py-1 text-xs rounded-full ${
                  task.status === 'OVERDUE' ? 'bg-red-100 text-red-800' :
                  task.status === 'SCHEDULED' ? 'bg-blue-100 text-blue-800' :
                  'bg-green-100 text-green-800'
                }`}>
                  {task.status.replace('_', ' ')}
                </span>
              </div>
            ))}
            {maintenanceTasks.length === 0 && (
              <p className="text-sm text-gray-500 text-center py-4">No maintenance tasks</p>
            )}
          </div>
        </div>
      </div>

      {/* Passenger Capacity and Driver Analytics Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* Passenger Capacity Widget */}
        <div className="card">
          <div className="section-header">
            <h3 className="font-semibold text-sidebar flex items-center gap-2">
              <UsersRound className="w-4 h-4 text-purple-500" />
              Passenger Capacity
            </h3>
            <span className="badge-info">
              {capacityData.length} vehicles
            </span>
          </div>
          <div className="space-y-3">
            {capacityData.slice(0, 3).map((vehicle) => {
              const percentage = vehicle.capacity > 0 ? (vehicle.currentPassengers / vehicle.capacity * 100) : 0;
              return (
                <div key={vehicle._id} className="p-3 border rounded-lg">
                  <div className="flex items-center justify-between mb-2">
                    <p className="text-sm font-medium">{vehicle.plateNumber}</p>
                    <span className="text-sm font-semibold">{percentage.toFixed(0)}%</span>
                  </div>
                  <div className="w-full bg-gray-200 rounded-full h-2">
                    <div 
                      className={`h-2 rounded-full ${
                        percentage <= 30 ? 'bg-green-500' :
                        percentage <= 60 ? 'bg-yellow-500' :
                        percentage <= 85 ? 'bg-orange-500' :
                        'bg-red-500'
                      }`}
                      style={{ width: `${Math.min(percentage, 100)}%` }}
                    />
                  </div>
                  <p className="text-xs text-gray-500 mt-1">
                    {vehicle.currentPassengers || 0} / {vehicle.capacity || 0} passengers
                  </p>
                </div>
              );
            })}
            {capacityData.length === 0 && (
              <p className="text-sm text-gray-500 text-center py-4">No capacity data</p>
            )}
          </div>
        </div>

        {/* Driver Analytics Widget */}
        <div className="card">
          <div className="section-header">
            <h3 className="font-semibold text-sidebar flex items-center gap-2">
              <Award className="w-4 h-4 text-yellow-500" />
              Driver Performance
            </h3>
            <span className="badge-warning">
              Top performers
            </span>
          </div>
          <div className="space-y-3">
            {driverAnalytics.slice(0, 3).map((driver, index) => (
              <div key={driver._id} className="flex items-center gap-3 p-3 border rounded-lg">
                <div className="w-8 h-8 rounded-full bg-yellow-100 flex items-center justify-center text-yellow-600 font-bold text-sm">
                  {index + 1}
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium truncate">{driver.name}</p>
                  <p className="text-xs text-gray-500">{driver.totalTrips || 0} trips</p>
                </div>
                <div className="flex items-center gap-1">
                  <Award className="w-3 h-3 text-yellow-500 fill-current" />
                  <span className="text-sm font-semibold">{(driver.avgRating || 0).toFixed(1)}</span>
                </div>
              </div>
            ))}
            {driverAnalytics.length === 0 && (
              <p className="text-sm text-gray-500 text-center py-4">No driver data</p>
            )}
          </div>
        </div>
      </div>

      <div className="card">
        <div className="section-header">
          <h3 className="font-semibold text-sidebar">Top routes — ዋና መስመሮች</h3>
          <span className="badge-info">
            <MapPin className="w-3 h-3" /> {canReports ? 'MongoDB aggregate' : 'N/A'}
          </span>
        </div>
        <div className="table-wrapper">
          <table>
            <thead>
              <tr>
                <th>Route</th>
                <th>Bookings</th>
                <th>Revenue (ETB)</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {(canReports ? topRoutes : []).length === 0 && (
                <tr>
                  <td colSpan={4} className="text-center text-gray-500 text-sm py-6">
                    {canReports ? 'No booking data yet — run seed and create bookings.' : 'Sign in as operator to view route analytics.'}
                  </td>
                </tr>
              )}
              {canReports &&
                topRoutes.map((r) => (
                  <tr key={String(r._id)}>
                    <td className="font-medium">{r.routeName}</td>
                    <td>{r.bookings}</td>
                    <td className="font-semibold">{Number(r.revenue || 0).toLocaleString()}</td>
                    <td>
                      <span className="badge-success">Active</span>
                    </td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="card animate-slide-up" style={{ animationDelay: '300ms' }}>
        <div className="section-header flex justify-between items-center mb-4">
          <div className="flex flex-col">
            <h3 className="font-semibold text-sidebar">Recent Bookings — የቅርብ ጊዜ ቦታ ማስያዝ</h3>
            <span className="badge-info flex items-center gap-1 mt-1 w-max">
              <Ticket className="w-3 h-3" /> Live Feed
            </span>
          </div>
          <Link to="/booking" className="text-sm font-medium text-primary hover:underline">
            View All
          </Link>
        </div>
        <div className="table-wrapper">
          <table>
            <thead>
              <tr>
                <th>Booking Ref</th>
                <th>Passenger</th>
                <th>Route</th>
                <th>Amount (ETB)</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {recentBookings.length === 0 && (
                <tr>
                  <td colSpan={5} className="text-center text-gray-500 text-sm py-6">
                    No recent bookings found.
                  </td>
                </tr>
              )}
              {recentBookings.map((b) => (
                <tr key={String(b._id)}>
                  <td className="font-medium">{b.bookingRef}</td>
                  <td>{b.passenger?.name || 'Unknown'}</td>
                  <td>{b.schedule?.route?.name || 'Unknown'}</td>
                  <td className="font-semibold">{Number(b.totalAmount || 0).toLocaleString()}</td>
                  <td>
                    <span className={`px-2 py-1 text-xs font-semibold rounded-full ${
                      b.status === 'CONFIRMED' || b.status === 'USED' 
                        ? 'bg-etgreen/10 text-etgreen' 
                        : b.status === 'CANCELLED' 
                        ? 'bg-etred/10 text-etred' 
                        : 'bg-gold/10 text-gold-dark'
                    }`}>
                      {b.status}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
      <div className="card animate-slide-up" style={{ animationDelay: '400ms' }}>
        <div className="section-header flex justify-between items-center mb-4">
          <div className="flex flex-col">
            <h3 className="font-semibold text-sidebar">Active Schedules — ንቁ መርሃ ግብሮች</h3>
            <span className="badge-warning flex items-center gap-1 mt-1 w-max">
              <Clock className="w-3 h-3" /> Upcoming
            </span>
          </div>
          <Link to="/schedules" className="text-sm font-medium text-primary hover:underline">
            View All
          </Link>
        </div>
        <div className="table-wrapper">
          <table>
            <thead>
              <tr>
                <th>Route</th>
                <th>Departure Time</th>
                <th>Vehicle</th>
                <th>Seats</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {activeSchedules.length === 0 && (
                <tr>
                  <td colSpan={5} className="text-center text-gray-500 text-sm py-6">
                    No active schedules found.
                  </td>
                </tr>
              )}
              {activeSchedules.map((s) => (
                <tr key={String(s._id)}>
                  <td className="font-medium">{s.route?.name || 'Unknown'}</td>
                  <td>{new Date(s.departureTime).toLocaleString()}</td>
                  <td>{s.vehicle?.plateNumber || 'Unknown'}</td>
                  <td>{s.availableSeats} / {s.totalSeats}</td>
                  <td>
                    <span className={`px-2 py-1 text-xs font-semibold rounded-full ${
                      s.status === 'BOARDING' 
                        ? 'bg-etgreen/10 text-etgreen' 
                        : 'bg-gold/10 text-gold-dark'
                    }`}>
                      {s.status}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

function buildFleetPieData(fleetAgg) {
  const map = {};
  (fleetAgg || []).forEach((row) => {
    const t = row._id?.type || 'UNKNOWN';
    map[t] = (map[t] || 0) + row.count;
  });
  const entries = Object.entries(map);
  if (!entries.length) {
    return [
      { name: 'Bus', value: 1 },
      { name: 'Minibus', value: 1 },
    ];
  }
  return entries.map(([name, value]) => ({ name, value }));
}
