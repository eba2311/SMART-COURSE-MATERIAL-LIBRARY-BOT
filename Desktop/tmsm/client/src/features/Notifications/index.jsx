import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import api from '../../lib/axios';
import toast from 'react-hot-toast';
import { Bell, CheckCheck, Filter, Search, Trash2, Archive, Settings, AlertTriangle, Info, CheckCircle, XCircle, Clock, Calendar, Download } from 'lucide-react';

export default function NotificationsPage() {
  const qc = useQueryClient();
  const [search, setSearch] = useState('');
  const [filterType, setFilterType] = useState('all'); // all, info, warning, error, success
  const [filterRead, setFilterRead] = useState('all'); // all, read, unread
  const [dateRange, setDateRange] = useState('all'); // all, today, week, month
  const [selectedNotifications, setSelectedNotifications] = useState([]);
  const [showSettings, setShowSettings] = useState(false);

  const { data, isLoading } = useQuery({
    queryKey: ['notifications'],
    queryFn: async () => {
      const { data: res } = await api.get('/notifications', { params: { limit: 50 } });
      return res;
    },
  });

  const list = data?.data || [];
  const unread = data?.unread ?? 0;

  const filtered = list.filter((n) => {
    const q = search.toLowerCase();
    const matchSearch = !q || n.title?.toLowerCase().includes(q) || n.message?.toLowerCase().includes(q);
    const matchType = filterType === 'all' || n.type === filterType;
    const matchRead = filterRead === 'all' || (filterRead === 'read' && n.isRead) || (filterRead === 'unread' && !n.isRead);
    return matchSearch && matchType && matchRead;
  });

  const deleteMut = useMutation({
    mutationFn: (ids) => api.delete('/notifications', { data: { ids } }),
    onSuccess: () => {
      toast.success('Notifications deleted');
      qc.invalidateQueries({ queryKey: ['notifications'] });
      setSelectedNotifications([]);
    },
    onError: (e) => toast.error(e.response?.data?.message || 'Failed'),
  });

  const archiveMut = useMutation({
    mutationFn: (ids) => api.patch('/notifications/archive', { ids }),
    onSuccess: () => {
      toast.success('Notifications archived');
      qc.invalidateQueries({ queryKey: ['notifications'] });
      setSelectedNotifications([]);
    },
    onError: (e) => toast.error(e.response?.data?.message || 'Failed'),
  });

  const markRead = useMutation({
    mutationFn: (id) => api.patch(`/notifications/${id}/read`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['notifications'] }),
  });

  const markAll = useMutation({
    mutationFn: () => api.patch('/notifications/read-all'),
    onSuccess: () => {
      toast.success('All read');
      qc.invalidateQueries({ queryKey: ['notifications'] });
    },
  });

  return (
    <div className="space-y-5">
      <div className="section-header">
        <div>
          <h1 className="page-title flex items-center gap-2">
            <Bell className="w-6 h-6 text-primary" />
            Notifications
          </h1>
          <p className="page-subtitle">{unread ? `${unread} unread` : 'All caught up'}</p>
        </div>
        <div className="flex items-center gap-2">
          <button type="button" className="btn-secondary flex items-center gap-2 text-sm" onClick={() => markAll.mutate()} disabled={markAll.isPending || !unread}>
            <CheckCheck className="w-4 h-4" />
            Mark all read
          </button>
          <button className="btn-secondary flex items-center gap-2 text-sm">
            <Settings className="w-4 h-4" />
            Settings
          </button>
        </div>
      </div>

      <div className="flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
          <input type="text" placeholder="Search notifications..." value={search} onChange={(e) => setSearch(e.target.value)} className="input pl-9" />
        </div>
        <select value={filterType} onChange={(e) => setFilterType(e.target.value)} className="input w-full sm:w-44">
          <option value="all">All Types</option>
          <option value="info">Info</option>
          <option value="warning">Warning</option>
          <option value="error">Error</option>
          <option value="success">Success</option>
        </select>
        <select value={filterRead} onChange={(e) => setFilterRead(e.target.value)} className="input w-full sm:w-44">
          <option value="all">All Status</option>
          <option value="unread">Unread</option>
          <option value="read">Read</option>
        </select>
      </div>

      {selectedNotifications.length > 0 && (
        <div className="card p-3 flex items-center justify-between">
          <span className="text-sm font-medium">{selectedNotifications.length} selected</span>
          <div className="flex items-center gap-2">
            <button onClick={() => archiveMut.mutate(selectedNotifications)} className="btn-secondary text-sm">
              <Archive className="w-4 h-4" />
              Archive
            </button>
            <button onClick={() => deleteMut.mutate(selectedNotifications)} className="btn-secondary text-sm text-red-600">
              <Trash2 className="w-4 h-4" />
              Delete
            </button>
          </div>
        </div>
      )}

      {isLoading && <p className="text-sm text-gray-500">Loading…</p>}

      <div className="space-y-2">
        {filtered.map((n) => {
          const typeIcon = n.type === 'warning' ? AlertTriangle : n.type === 'error' ? XCircle : n.type === 'success' ? CheckCircle : Info;
          const typeColor = n.type === 'warning' ? 'text-yellow-600' : n.type === 'error' ? 'text-red-600' : n.type === 'success' ? 'text-green-600' : 'text-blue-600';
          return (
            <div
              key={n._id}
              className={`card flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 ${n.isRead ? 'opacity-70' : 'ring-1 ring-primary/20'}`}
            >
              <div className="flex items-start gap-3 flex-1">
                <input
                  type="checkbox"
                  checked={selectedNotifications.includes(n._id)}
                  onChange={(e) => {
                    if (e.target.checked) {
                      setSelectedNotifications([...selectedNotifications, n._id]);
                    } else {
                      setSelectedNotifications(selectedNotifications.filter(id => id !== n._id));
                    }
                  }}
                  className="mt-1"
                />
                <div className={`w-8 h-8 rounded-lg bg-gray-100 flex items-center justify-center ${typeColor}`}>
                  <typeIcon className="w-4 h-4" />
                </div>
                <div className="flex-1">
                  <p className="font-semibold text-sidebar">{n.title}</p>
                  {n.titleAm && <p className="text-sm font-amharic text-gray-600">{n.titleAm}</p>}
                  <p className="text-sm text-gray-600 mt-1">{n.message}</p>
                  <div className="flex items-center gap-2 mt-1">
                    <p className="text-[11px] text-gray-400">
                      <Clock className="w-3 h-3 inline mr-1" />
                      {new Date(n.createdAt).toLocaleString('en-GB', { timeZone: 'Africa/Addis_Ababa' })}
                    </p>
                    <span className={`badge-${n.type === 'warning' ? 'warning' : n.type === 'error' ? 'danger' : n.type === 'success' ? 'success' : 'info'} text-[10px]`}>
                      {n.type || 'info'}
                    </span>
                  </div>
                </div>
              </div>
              <div className="flex items-center gap-2">
                {!n.isRead && (
                  <button type="button" className="btn-primary !py-2 text-xs" onClick={() => markRead.mutate(n._id)}>
                    Mark read
                  </button>
                )}
                <button type="button" className="btn-secondary !py-2 text-xs text-red-600" onClick={() => deleteMut.mutate([n._id])}>
                  <Trash2 className="w-3 h-3" />
                </button>
              </div>
            </div>
          );
        })}
        {!isLoading && filtered.length === 0 && <p className="text-sm text-gray-500">No notifications found.</p>}
      </div>
    </div>
  );
}
