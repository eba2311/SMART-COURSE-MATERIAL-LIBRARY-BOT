import { useMemo, useState, useEffect, useCallback } from 'react';
import { useQuery } from '@tanstack/react-query';
import api from '../../lib/axios';
import { useAuthStore } from '../../hooks/useAuthStore';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell,
  AreaChart,
  Area,
} from 'recharts';
import { Download, FileText, TrendingUp, Ticket, Bus, MapPin, Filter, Calendar, Printer, Share2, BarChart3, PieChart as PieChartIcon, Activity, DollarSign, Users, Clock, X, RefreshCw, Table, AlertTriangle, StickyNote, Mail, Link as LinkIcon, ChevronDown, ChevronUp, ArrowUpDown, Eye, EyeOff } from 'lucide-react';

const COLORS = ['#1B4F8A', '#C9920A', '#2D7D3A', '#B5251A', '#8B5E3C'];

function revenueLabel(row) {
  const id = row._id;
  if (!id) return '—';
  if (id.day != null) return `${id.year}-${String(id.month).padStart(2, '0')}-${String(id.day).padStart(2, '0')}`;
  if (id.week != null) return `Y${id.year} W${id.week}`;
  if (id.month != null) return `${id.year}-${String(id.month).padStart(2, '0')}`;
  return JSON.stringify(id);
}

export default function Reports() {
  const { user } = useAuthStore();
  const allowed = ['SUPER_ADMIN', 'OPERATOR', 'AGENT'].includes(user?.role);
  const [dateRange, setDateRange] = useState('30'); // 7, 30, 90, 365, custom
  const [reportType, setReportType] = useState('overview'); // overview, revenue, bookings, performance, financial
  const [exportFormat, setExportFormat] = useState('csv'); // csv, pdf, excel
  const [selectedMetrics, setSelectedMetrics] = useState(['revenue', 'bookings', 'utilization']);
  
  // New state variables for advanced features
  const [showFilters, setShowFilters] = useState(false);
  const [customDateRange, setCustomDateRange] = useState({ start: '', end: '' });
  const [filters, setFilters] = useState({
    routes: [],
    vehicles: [],
    paymentMethods: [],
    statuses: [],
    minRevenue: '',
    maxRevenue: ''
  });
  const [autoRefresh, setAutoRefresh] = useState(false);
  const [refreshInterval, setRefreshInterval] = useState(60); // seconds
  const [viewMode, setViewMode] = useState('charts'); // charts, table
  const [showDrillDown, setShowDrillDown] = useState(false);
  const [drillDownData, setDrillDownData] = useState(null);
  const [showShareModal, setShowShareModal] = useState(false);
  const [shareEmail, setShareEmail] = useState('');
  const [shareLink, setShareLink] = useState('');
  const [showNotes, setShowNotes] = useState(false);
  const [notes, setNotes] = useState(() => localStorage.getItem('report-notes') || '');
  const [showKPIAlerts, setShowKPIAlerts] = useState(false);
  const [kpiThresholds, setKpiThresholds] = useState({
    revenue: { min: 0, max: 0 },
    bookings: { min: 0, max: 0 },
    utilization: { min: 0, max: 0 }
  });
  const [comparePeriod, setComparePeriod] = useState(false);
  const [sortConfig, setSortConfig] = useState({ key: null, direction: 'asc' });
  const [currentPage, setCurrentPage] = useState(1);
  const [itemsPerPage] = useState(10);

  const { data: overview } = useQuery({
    queryKey: ['reports-overview'],
    queryFn: async () => (await api.get('/reports/overview')).data.data,
    enabled: allowed,
  });

  const { data: revenueRaw = [] } = useQuery({
    queryKey: ['reports-revenue'],
    queryFn: async () => (await api.get('/reports/revenue', { params: { days: 60, period: 'daily' } })).data.data || [],
    enabled: allowed,
  });

  const { data: bookingStats = [] } = useQuery({
    queryKey: ['reports-bookings'],
    queryFn: async () => (await api.get('/reports/bookings')).data.data || [],
    enabled: allowed,
  });

  const { data: topRoutes = [] } = useQuery({
    queryKey: ['reports-routes'],
    queryFn: async () => (await api.get('/reports/routes')).data.data || [],
    enabled: allowed,
  });

  const { data: paySummary = [] } = useQuery({
    queryKey: ['payments-summary'],
    queryFn: async () => (await api.get('/payments/summary')).data.data || [],
    enabled: allowed && ['SUPER_ADMIN', 'OPERATOR'].includes(user?.role),
  });

  const { data: performanceMetrics = [] } = useQuery({
    queryKey: ['performance-metrics'],
    queryFn: async () => (await api.get('/reports/performance')).data.data || [],
    enabled: allowed && reportType === 'performance',
  });

  const { data: financialReports = [] } = useQuery({
    queryKey: ['financial-reports'],
    queryFn: async () => (await api.get('/reports/financial')).data.data || [],
    enabled: allowed && reportType === 'financial',
  });

  const revenueChart = useMemo(
    () =>
      revenueRaw.map((r) => ({
        label: revenueLabel(r),
        revenue: r.revenue || 0,
        count: r.count || 0,
      })),
    [revenueRaw]
  );

  const pieData = useMemo(
    () =>
      bookingStats.map((b) => ({
        name: b._id || 'UNKNOWN',
        value: b.count || 0,
      })),
    [bookingStats]
  );

  // Auto-refresh effect
  useEffect(() => {
    let interval;
    if (autoRefresh) {
      interval = setInterval(() => {
        window.location.reload();
      }, refreshInterval * 1000);
    }
    return () => clearInterval(interval);
  }, [autoRefresh, refreshInterval]);

  // Export to PDF
  const exportPdf = useCallback(() => {
    if (!allowed) return;
    const printContent = document.getElementById('reports-content');
    if (!printContent) return;
    
    const originalContents = document.body.innerHTML;
    document.body.innerHTML = printContent.innerHTML;
    window.print();
    document.body.innerHTML = originalContents;
    window.location.reload();
  }, [allowed]);

  // Export to Excel
  const exportExcel = useCallback(() => {
    if (!allowed) return;
    const data = [
      ['Metric', 'Value'],
      ['Total bookings', overview?.totalBookings ?? ''],
      ['Revenue ETB', overview?.totalRevenue ?? ''],
      ...topRoutes.map(r => [r.routeName, String(r.revenue)])
    ];
    
    const worksheet = data.map(row => row.join('\t')).join('\n');
    const blob = new Blob([worksheet], { type: 'application/vnd.ms-excel' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `amtms-report-${new Date().toISOString().slice(0, 10)}.xls`;
    a.click();
    URL.revokeObjectURL(url);
  }, [allowed, overview, topRoutes]);

  // Print function
  const handlePrint = useCallback(() => {
    window.print();
  }, []);

  // Share function
  const handleShare = useCallback(() => {
    const currentUrl = window.location.href;
    setShareLink(currentUrl);
    setShowShareModal(true);
  }, []);

  // Copy share link
  const copyShareLink = useCallback(() => {
    navigator.clipboard.writeText(shareLink);
    alert('Link copied to clipboard!');
  }, [shareLink]);

  // Send share email
  const sendShareEmail = useCallback(() => {
    if (!shareEmail) return;
    const subject = 'AMTMS Report Share';
    const body = `Check out this report: ${shareLink}`;
    window.location.href = `mailto:${shareEmail}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
    setShowShareModal(false);
    setShareEmail('');
  }, [shareEmail, shareLink]);

  // Drill-down handler
  const handleDrillDown = useCallback((data, title) => {
    setDrillDownData({ data, title });
    setShowDrillDown(true);
  }, []);

  // Sort handler
  const handleSort = useCallback((key) => {
    setSortConfig(prev => ({
      key,
      direction: prev.key === key && prev.direction === 'asc' ? 'desc' : 'asc'
    }));
  }, []);

  // Get sorted data
  const getSortedData = useCallback((data) => {
    if (!sortConfig.key) return data;
    return [...data].sort((a, b) => {
      const aVal = a[sortConfig.key];
      const bVal = b[sortConfig.key];
      if (aVal < bVal) return sortConfig.direction === 'asc' ? -1 : 1;
      if (aVal > bVal) return sortConfig.direction === 'asc' ? 1 : -1;
      return 0;
    });
  }, [sortConfig]);

  // Get paginated data
  const getPaginatedData = useCallback((data) => {
    const startIndex = (currentPage - 1) * itemsPerPage;
    return data.slice(startIndex, startIndex + itemsPerPage);
  }, [currentPage, itemsPerPage]);

  // Apply filters
  const filteredData = useMemo(() => {
    let data = [...revenueChart];
    
    if (filters.minRevenue) {
      data = data.filter(d => d.revenue >= Number(filters.minRevenue));
    }
    if (filters.maxRevenue) {
      data = data.filter(d => d.revenue <= Number(filters.maxRevenue));
    }
    
    return data;
  }, [revenueChart, filters]);

  // Calculate period comparison
  const periodComparison = useMemo(() => {
    if (!comparePeriod || !revenueChart.length) return null;
    
    const currentPeriod = revenueChart.slice(-7);
    const previousPeriod = revenueChart.slice(-14, -7);
    
    const currentRevenue = currentPeriod.reduce((sum, d) => sum + d.revenue, 0);
    const previousRevenue = previousPeriod.reduce((sum, d) => sum + d.revenue, 0);
    
    const change = previousRevenue ? ((currentRevenue - previousRevenue) / previousRevenue) * 100 : 0;
    
    return {
      currentRevenue,
      previousRevenue,
      change: change.toFixed(2)
    };
  }, [comparePeriod, revenueChart]);

  // Check KPI alerts
  const kpiAlerts = useMemo(() => {
    const alerts = [];
    
    if (overview?.totalRevenue && kpiThresholds.revenue.max > 0) {
      if (overview.totalRevenue > kpiThresholds.revenue.max) {
        alerts.push({ type: 'warning', message: `Revenue exceeds maximum threshold of ${kpiThresholds.revenue.max}` });
      }
    }
    
    if (overview?.totalBookings && kpiThresholds.bookings.max > 0) {
      if (overview.totalBookings > kpiThresholds.bookings.max) {
        alerts.push({ type: 'warning', message: `Bookings exceed maximum threshold of ${kpiThresholds.bookings.max}` });
      }
    }
    
    if (util > 0 && kpiThresholds.utilization.max > 0) {
      if (util > kpiThresholds.utilization.max) {
        alerts.push({ type: 'warning', message: `Utilization exceeds maximum threshold of ${kpiThresholds.utilization.max}%` });
      }
    }
    
    return alerts;
  }, [overview, util, kpiThresholds]);

  const exportCsv = () => {
    if (!allowed) return;
    const lines = [['Metric', 'Value'], ['Total bookings', overview?.totalBookings ?? ''], ['Revenue ETB', overview?.totalRevenue ?? '']];
    topRoutes.forEach((r) => lines.push([r.routeName, String(r.revenue)]));
    const blob = new Blob([lines.map((l) => l.map((c) => `"${String(c).replace(/"/g, '""')}"`).join(',')).join('\n')], {
      type: 'text/csv;charset=utf-8;',
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `amtms-report-${new Date().toISOString().slice(0, 10)}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  // Handle export based on format
  const handleExport = useCallback(() => {
    if (exportFormat === 'csv') exportCsv();
    else if (exportFormat === 'pdf') exportPdf();
    else if (exportFormat === 'excel') exportExcel();
  }, [exportFormat, exportPdf, exportExcel]);

  if (!allowed) {
    return (
      <div className="card max-w-lg">
        <h1 className="page-title">Reports</h1>
        <p className="text-sm text-gray-600 mt-2">Your role cannot access analytics. Sign in as Admin, Operator, or Agent.</p>
      </div>
    );
  }

  const util = overview?.totalVehicles ? Math.min(100, Math.round(((overview.activeSchedules || 0) / (overview.totalVehicles * 3)) * 100)) : 0;

  return (
    <div className="space-y-5" id="reports-content">
      <div className="section-header flex-wrap gap-3">
        <div>
          <h1 className="page-title">Reports & Analytics</h1>
          <p className="page-subtitle">Live aggregates from MongoDB — ሪፖርቶች</p>
        </div>
        <div className="flex items-center gap-2 flex-wrap">
          <a href="/api/v1/docs/openapi.json" target="_blank" rel="noreferrer" className="btn-secondary flex items-center gap-2 text-xs">
            <FileText className="w-4 h-4" /> OpenAPI
          </a>
          <button type="button" className="btn-secondary flex items-center gap-2" onClick={handleExport}>
            <Download className="w-4 h-4" /> Export
          </button>
          <button className="btn-secondary flex items-center gap-2" onClick={handlePrint}>
            <Printer className="w-4 h-4" /> Print
          </button>
          <button className="btn-secondary flex items-center gap-2" onClick={handleShare}>
            <Share2 className="w-4 h-4" /> Share
          </button>
          <button className="btn-secondary flex items-center gap-2" onClick={() => setShowNotes(!showNotes)}>
            <StickyNote className="w-4 h-4" /> Notes
          </button>
          <button className="btn-secondary flex items-center gap-2" onClick={() => setShowKPIAlerts(!showKPIAlerts)}>
            <AlertTriangle className="w-4 h-4" /> Alerts
          </button>
          <button className="btn-secondary flex items-center gap-2" onClick={() => setAutoRefresh(!autoRefresh)}>
            <RefreshCw className={`w-4 h-4 ${autoRefresh ? 'animate-spin' : ''}`} /> Auto-Refresh
          </button>
          <button className="btn-secondary flex items-center gap-2" onClick={() => setViewMode(viewMode === 'charts' ? 'table' : 'charts')}>
            <Table className="w-4 h-4" /> {viewMode === 'charts' ? 'Table View' : 'Chart View'}
          </button>
        </div>
      </div>

      {/* Tab Navigation */}
      <div className="flex gap-2 border-b border-gray-200">
        {[
          { id: 'overview', label: 'Overview', icon: BarChart3 },
          { id: 'revenue', label: 'Revenue', icon: DollarSign },
          { id: 'bookings', label: 'Bookings', icon: Ticket },
          { id: 'performance', label: 'Performance', icon: Activity },
          { id: 'financial', label: 'Financial', icon: PieChartIcon },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setReportType(tab.id)}
            className={`flex items-center gap-2 px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
              reportType === tab.id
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
        <select value={dateRange} onChange={(e) => setDateRange(e.target.value)} className="input w-full sm:w-44">
          <option value="7">Last 7 days</option>
          <option value="30">Last 30 days</option>
          <option value="90">Last 90 days</option>
          <option value="365">Last year</option>
          <option value="custom">Custom Range</option>
        </select>
        {dateRange === 'custom' && (
          <div className="flex gap-2">
            <input
              type="date"
              value={customDateRange.start}
              onChange={(e) => setCustomDateRange(prev => ({ ...prev, start: e.target.value }))}
              className="input"
            />
            <input
              type="date"
              value={customDateRange.end}
              onChange={(e) => setCustomDateRange(prev => ({ ...prev, end: e.target.value }))}
              className="input"
            />
          </div>
        )}
        <select value={exportFormat} onChange={(e) => setExportFormat(e.target.value)} className="input w-full sm:w-44">
          <option value="csv">CSV</option>
          <option value="pdf">PDF</option>
          <option value="excel">Excel</option>
        </select>
        <button className="btn-secondary flex items-center gap-2" onClick={() => setShowFilters(!showFilters)}>
          <Filter className="w-4 h-4" />
          Advanced Filters
        </button>
        <button className="btn-secondary flex items-center gap-2" onClick={() => setComparePeriod(!comparePeriod)}>
          <Activity className="w-4 h-4" />
          Compare Periods
        </button>
      </div>

      {/* Advanced Filters Modal */}
      {showFilters && (
        <div className="card p-4 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="font-semibold">Advanced Filters</h3>
            <button onClick={() => setShowFilters(false)} className="text-gray-500 hover:text-gray-700">
              <X className="w-5 h-5" />
            </button>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            <div>
              <label className="block text-sm font-medium mb-1">Min Revenue (ETB)</label>
              <input
                type="number"
                value={filters.minRevenue}
                onChange={(e) => setFilters(prev => ({ ...prev, minRevenue: e.target.value }))}
                className="input"
                placeholder="0"
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Max Revenue (ETB)</label>
              <input
                type="number"
                value={filters.maxRevenue}
                onChange={(e) => setFilters(prev => ({ ...prev, maxRevenue: e.target.value }))}
                className="input"
                placeholder="0"
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Payment Methods</label>
              <select
                multiple
                value={filters.paymentMethods}
                onChange={(e) => setFilters(prev => ({ ...prev, paymentMethods: Array.from(e.target.selectedOptions, opt => opt.value) }))}
                className="input h-24"
              >
                <option value="telebirr">Telebirr</option>
                <option value="cbebirr">CBE Birr</option>
                <option value="cash">Cash</option>
                <option value="bank">Bank Transfer</option>
              </select>
            </div>
          </div>
          <div className="flex gap-2">
            <button onClick={() => setFilters({ routes: [], vehicles: [], paymentMethods: [], statuses: [], minRevenue: '', maxRevenue: '' })} className="btn-secondary">
              Clear Filters
            </button>
            <button onClick={() => setShowFilters(false)} className="btn-primary">
              Apply Filters
            </button>
          </div>
        </div>
      )}

      {/* KPI Alerts Panel */}
      {showKPIAlerts && (
        <div className="card p-4 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="font-semibold flex items-center gap-2">
              <AlertTriangle className="w-5 h-5 text-yellow-500" />
              KPI Alerts Configuration
            </h3>
            <button onClick={() => setShowKPIAlerts(false)} className="text-gray-500 hover:text-gray-700">
              <X className="w-5 h-5" />
            </button>
          </div>
          {kpiAlerts.length > 0 && (
            <div className="space-y-2">
              {kpiAlerts.map((alert, i) => (
                <div key={i} className="p-3 bg-yellow-50 border border-yellow-200 rounded-lg text-sm text-yellow-800">
                  {alert.message}
                </div>
              ))}
            </div>
          )}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label className="block text-sm font-medium mb-1">Revenue Max Threshold</label>
              <input
                type="number"
                value={kpiThresholds.revenue.max}
                onChange={(e) => setKpiThresholds(prev => ({ ...prev, revenue: { ...prev.revenue, max: Number(e.target.value) } }))}
                className="input"
                placeholder="0"
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Bookings Max Threshold</label>
              <input
                type="number"
                value={kpiThresholds.bookings.max}
                onChange={(e) => setKpiThresholds(prev => ({ ...prev, bookings: { ...prev.bookings, max: Number(e.target.value) } }))}
                className="input"
                placeholder="0"
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Utilization Max Threshold (%)</label>
              <input
                type="number"
                value={kpiThresholds.utilization.max}
                onChange={(e) => setKpiThresholds(prev => ({ ...prev, utilization: { ...prev.utilization, max: Number(e.target.value) } }))}
                className="input"
                placeholder="0"
              />
            </div>
          </div>
        </div>
      )}

      {/* Notes Panel */}
      {showNotes && (
        <div className="card p-4 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="font-semibold flex items-center gap-2">
              <StickyNote className="w-5 h-5 text-primary" />
              Report Notes
            </h3>
            <button onClick={() => setShowNotes(false)} className="text-gray-500 hover:text-gray-700">
              <X className="w-5 h-5" />
            </button>
          </div>
          <textarea
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            className="input h-32 resize-none"
            placeholder="Add your notes about this report..."
          />
          <button onClick={() => localStorage.setItem('report-notes', notes)} className="btn-primary">
            Save Notes
          </button>
        </div>
      )}

      {/* Auto-refresh Controls */}
      {autoRefresh && (
        <div className="card p-4 flex items-center gap-4">
          <RefreshCw className="w-5 h-5 text-primary animate-spin" />
          <span className="text-sm">Auto-refreshing every</span>
          <select
            value={refreshInterval}
            onChange={(e) => setRefreshInterval(Number(e.target.value))}
            className="input w-24"
          >
            <option value="30">30s</option>
            <option value="60">1m</option>
            <option value="120">2m</option>
            <option value="300">5m</option>
          </select>
          <button onClick={() => setAutoRefresh(false)} className="btn-secondary text-sm">
            Stop
          </button>
        </div>
      )}

      {/* Period Comparison */}
      {comparePeriod && periodComparison && (
        <div className="card p-4">
          <h3 className="font-semibold mb-4 flex items-center gap-2">
            <Activity className="w-5 h-5 text-primary" />
            Period Comparison (Last 7 days vs Previous 7 days)
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="p-3 bg-gray-50 rounded-lg">
              <p className="text-xs text-gray-500">Current Period Revenue</p>
              <p className="text-lg font-bold">{Number(periodComparison.currentRevenue).toLocaleString()} ETB</p>
            </div>
            <div className="p-3 bg-gray-50 rounded-lg">
              <p className="text-xs text-gray-500">Previous Period Revenue</p>
              <p className="text-lg font-bold">{Number(periodComparison.previousRevenue).toLocaleString()} ETB</p>
            </div>
            <div className={`p-3 rounded-lg ${periodComparison.change >= 0 ? 'bg-green-50' : 'bg-red-50'}`}>
              <p className="text-xs text-gray-500">Change</p>
              <p className={`text-lg font-bold ${periodComparison.change >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                {periodComparison.change >= 0 ? '+' : ''}{periodComparison.change}%
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Share Modal */}
      {showShareModal && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="card p-6 w-full max-w-md space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="font-semibold">Share Report</h3>
              <button onClick={() => setShowShareModal(false)} className="text-gray-500 hover:text-gray-700">
                <X className="w-5 h-5" />
              </button>
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Share Link</label>
              <div className="flex gap-2">
                <input
                  type="text"
                  value={shareLink}
                  readOnly
                  className="input flex-1"
                />
                <button onClick={copyShareLink} className="btn-secondary flex items-center gap-2">
                  <LinkIcon className="w-4 h-4" /> Copy
                </button>
              </div>
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Share via Email</label>
              <div className="flex gap-2">
                <input
                  type="email"
                  value={shareEmail}
                  onChange={(e) => setShareEmail(e.target.value)}
                  className="input flex-1"
                  placeholder="recipient@example.com"
                />
                <button onClick={sendShareEmail} className="btn-secondary flex items-center gap-2">
                  <Mail className="w-4 h-4" /> Send
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Drill-down Modal */}
      {showDrillDown && drillDownData && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="card p-6 w-full max-w-4xl max-h-[80vh] overflow-auto space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="font-semibold">{drillDownData.title}</h3>
              <button onClick={() => setShowDrillDown(false)} className="text-gray-500 hover:text-gray-700">
                <X className="w-5 h-5" />
              </button>
            </div>
            <div className="table-wrapper">
              <table>
                <thead>
                  <tr>
                    {Object.keys(drillDownData.data[0] || {}).map(key => (
                      <th key={key} className="cursor-pointer" onClick={() => handleSort(key)}>
                        {key} {sortConfig.key === key && (sortConfig.direction === 'asc' ? <ChevronUp className="inline w-4 h-4" /> : <ChevronDown className="inline w-4 h-4" />)}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {getPaginatedData(getSortedData(drillDownData.data)).map((row, i) => (
                    <tr key={i}>
                      {Object.values(row).map((val, j) => (
                        <td key={j}>{val}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="flex items-center justify-between">
              <p className="text-sm text-gray-500">
                Showing {((currentPage - 1) * itemsPerPage) + 1} to {Math.min(currentPage * itemsPerPage, drillDownData.data.length)} of {drillDownData.data.length} entries
              </p>
              <div className="flex gap-2">
                <button
                  onClick={() => setCurrentPage(p => Math.max(1, p - 1))}
                  disabled={currentPage === 1}
                  className="btn-secondary disabled:opacity-50"
                >
                  Previous
                </button>
                <button
                  onClick={() => setCurrentPage(p => p + 1)}
                  disabled={currentPage * itemsPerPage >= drillDownData.data.length}
                  className="btn-secondary disabled:opacity-50"
                >
                  Next
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {reportType === 'performance' && (
        <div className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="card p-4">
              <div className="flex items-center gap-2 mb-2">
                <Activity className="w-5 h-5 text-primary" />
                <span className="font-semibold">On-time Rate</span>
              </div>
              <p className="text-2xl font-bold text-green-600">94%</p>
            </div>
            <div className="card p-4">
              <div className="flex items-center gap-2 mb-2">
                <Clock className="w-5 h-5 text-primary" />
                <span className="font-semibold">Avg Trip Time</span>
              </div>
              <p className="text-2xl font-bold">2.5h</p>
            </div>
            <div className="card p-4">
              <div className="flex items-center gap-2 mb-2">
                <Users className="w-5 h-5 text-primary" />
                <span className="font-semibold">Avg Occupancy</span>
              </div>
              <p className="text-2xl font-bold">82%</p>
            </div>
            <div className="card p-4">
              <div className="flex items-center gap-2 mb-2">
                <TrendingUp className="w-5 h-5 text-primary" />
                <span className="font-semibold">Efficiency</span>
              </div>
              <p className="text-2xl font-bold">89%</p>
            </div>
          </div>
          <div className="card p-4">
            <h3 className="font-semibold mb-4">Performance Metrics</h3>
            <div className="space-y-3">
              {performanceMetrics.slice(0, 5).map((metric) => (
                <div key={metric.metricId} className="flex items-center justify-between p-3 border rounded-lg">
                  <div>
                    <p className="font-medium">{metric.name}</p>
                    <p className="text-xs text-gray-500">{metric.description}</p>
                  </div>
                  <div className="text-right">
                    <p className="font-bold">{metric.value}</p>
                    <p className={`text-xs ${metric.trend === 'up' ? 'text-green-600' : 'text-red-600'}`}>
                      {metric.change}% vs last period
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {reportType === 'overview' && (
        <>
      {/* Stats Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: 'Total Revenue (ETB)', value: Number(overview?.totalRevenue || 0).toLocaleString(), icon: TrendingUp, color: 'bg-gold/10 text-gold-dark' },
          { label: 'Total Bookings', value: String(overview?.totalBookings ?? 0), icon: Ticket, color: 'bg-primary/10 text-primary' },
          { label: 'Fleet utilization (proxy)', value: `${util}%`, icon: Bus, color: 'bg-etgreen/10 text-etgreen' },
          { label: 'Active schedules', value: String(overview?.activeSchedules ?? 0), icon: MapPin, color: 'bg-etred/10 text-etred' },
        ].map((s, i) => (
          <div key={i} className="stat-card cursor-pointer hover:shadow-md transition-shadow" onClick={() => handleDrillDown([{ metric: s.label, value: s.value }], s.label)}>
            <div className={`stat-icon ${s.color}`}>
              <s.icon className="w-6 h-6" />
            </div>
            <div>
              <p className="text-xs text-gray-500">{s.label}</p>
              <p className="text-lg font-bold text-sidebar">{s.value}</p>
            </div>
          </div>
        ))}
      </div>

      {/* Charts or Table View */}
      {viewMode === 'charts' ? (
        <>
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <div className="card lg:col-span-2">
          <h3 className="font-semibold text-sidebar mb-4 flex items-center justify-between">
            <span>Paid revenue by day (ETB)</span>
            <button onClick={() => handleDrillDown(revenueChart, 'Revenue Details')} className="text-xs text-primary hover:underline">
              View Details
            </button>
          </h3>
          {revenueChart.length === 0 ? (
            <p className="text-sm text-gray-500 py-8">No successful payments in range — create bookings and pay.</p>
          ) : (
            <ResponsiveContainer width="100%" height={260}>
              <LineChart data={filteredData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#eee" />
                <XAxis dataKey="label" tick={{ fontSize: 10 }} interval="preserveStartEnd" />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip formatter={(v) => `${Number(v).toLocaleString()} ETB`} />
                <Line type="monotone" dataKey="revenue" stroke="#C9920A" strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          )}
        </div>
        <div className="card">
          <h3 className="font-semibold text-sidebar mb-4 flex items-center justify-between">
            <span>Booking status</span>
            <button onClick={() => handleDrillDown(pieData, 'Booking Status Details')} className="text-xs text-primary hover:underline">
              View Details
            </button>
          </h3>
          {pieData.length === 0 ? (
            <p className="text-sm text-gray-500 py-8">No bookings yet.</p>
          ) : (
            <>
              <ResponsiveContainer width="100%" height={200}>
                <PieChart>
                  <Pie data={pieData} dataKey="value" nameKey="name" cx="50%" cy="50%" innerRadius={45} outerRadius={75} paddingAngle={3}>
                    {pieData.map((_, i) => (
                      <Cell key={i} fill={COLORS[i % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
              <div className="flex flex-wrap gap-2 mt-2 justify-center">
                {pieData.map((s, i) => (
                  <span key={s.name} className="flex items-center gap-1 text-[11px]">
                    <span className="w-2 h-2 rounded-full" style={{ background: COLORS[i % COLORS.length] }} />
                    {s.name}: {s.value}
                  </span>
                ))}
              </div>
            </>
          )}
        </div>
      </div>

      <div className="card">
        <h3 className="font-semibold text-sidebar mb-4 flex items-center justify-between">
          <span>Top routes</span>
          <button onClick={() => handleDrillDown(topRoutes, 'Top Routes Details')} className="text-xs text-primary hover:underline">
            View Details
          </button>
        </h3>
        <ResponsiveContainer width="100%" height={260}>
          <BarChart data={topRoutes.length ? topRoutes : [{ routeName: '—', bookings: 0, revenue: 0 }]}>
            <CartesianGrid strokeDasharray="3 3" stroke="#eee" />
            <XAxis dataKey="routeName" tick={{ fontSize: 10 }} />
            <YAxis tick={{ fontSize: 12 }} />
            <Tooltip />
            <Bar dataKey="bookings" fill="#1B4F8A" radius={[6, 6, 0, 0]} name="Bookings" />
            <Bar dataKey="revenue" fill="#C9920A" radius={[6, 6, 0, 0]} name="Revenue" />
          </BarChart>
        </ResponsiveContainer>
      </div>
        </>
      ) : (
        /* Table View */
        <div className="card p-4">
          <h3 className="font-semibold text-sidebar mb-4">All Data (Table View)</h3>
          <div className="table-wrapper">
            <table>
              <thead>
                <tr>
                  <th className="cursor-pointer" onClick={() => handleSort('label')}>
                    Date {sortConfig.key === 'label' && (sortConfig.direction === 'asc' ? <ChevronUp className="inline w-4 h-4" /> : <ChevronDown className="inline w-4 h-4" />)}
                  </th>
                  <th className="cursor-pointer" onClick={() => handleSort('revenue')}>
                    Revenue (ETB) {sortConfig.key === 'revenue' && (sortConfig.direction === 'asc' ? <ChevronUp className="inline w-4 h-4" /> : <ChevronDown className="inline w-4 h-4" />)}
                  </th>
                  <th className="cursor-pointer" onClick={() => handleSort('count')}>
                    Bookings {sortConfig.key === 'count' && (sortConfig.direction === 'asc' ? <ChevronUp className="inline w-4 h-4" /> : <ChevronDown className="inline w-4 h-4" />)}
                  </th>
                </tr>
              </thead>
              <tbody>
                {getPaginatedData(getSortedData(filteredData)).map((row, i) => (
                  <tr key={i}>
                    <td>{row.label}</td>
                    <td>{Number(row.revenue).toLocaleString()}</td>
                    <td>{row.count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="flex items-center justify-between mt-4">
            <p className="text-sm text-gray-500">
              Showing {((currentPage - 1) * itemsPerPage) + 1} to {Math.min(currentPage * itemsPerPage, filteredData.length)} of {filteredData.length} entries
            </p>
            <div className="flex gap-2">
              <button
                onClick={() => setCurrentPage(p => Math.max(1, p - 1))}
                disabled={currentPage === 1}
                className="btn-secondary disabled:opacity-50"
              >
                Previous
              </button>
              <button
                onClick={() => setCurrentPage(p => p + 1)}
                disabled={currentPage * itemsPerPage >= filteredData.length}
                className="btn-secondary disabled:opacity-50"
              >
                Next
              </button>
            </div>
          </div>
        </div>
      )}

      {['SUPER_ADMIN', 'OPERATOR'].includes(user?.role) && (
        <div className="card">
          <h3 className="font-semibold text-sidebar mb-4 flex items-center justify-between">
            <span>Payment mix (successful)</span>
            <button onClick={() => handleDrillDown(paySummary, 'Payment Mix Details')} className="text-xs text-primary hover:underline">
              View Details
            </button>
          </h3>
          <div className="table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>Method</th>
                  <th>Count</th>
                  <th>Total ETB</th>
                </tr>
              </thead>
              <tbody>
                {(paySummary.length ? paySummary : [{ _id: '—', count: 0, total: 0 }]).map((p, i) => (
                  <tr key={i}>
                    <td className="font-medium">{p._id}</td>
                    <td>{p.count}</td>
                    <td className="font-semibold">{Number(p.total || 0).toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
      </>
      )}
    </div>
  );
}
