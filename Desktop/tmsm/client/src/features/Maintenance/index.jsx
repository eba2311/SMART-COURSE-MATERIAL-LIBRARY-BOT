import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import api from '../../lib/axios';
import { Calendar, Wrench, AlertTriangle, CheckCircle, Clock, Filter, Plus, Car, History, Settings } from 'lucide-react';

const statusColors = {
  SCHEDULED: 'bg-blue-100 text-blue-800',
  IN_PROGRESS: 'bg-yellow-100 text-yellow-800',
  COMPLETED: 'bg-green-100 text-green-800',
  OVERDUE: 'bg-red-100 text-red-800',
  CANCELLED: 'bg-gray-100 text-gray-800'
};

const priorityColors = {
  LOW: 'bg-gray-100 text-gray-800',
  MEDIUM: 'bg-yellow-100 text-yellow-800',
  HIGH: 'bg-orange-100 text-orange-800',
  CRITICAL: 'bg-red-100 text-red-800'
};

export default function Maintenance() {
  const [filterStatus, setFilterStatus] = useState('all');
  const [filterPriority, setFilterPriority] = useState('all');
  const [selectedVehicle, setSelectedVehicle] = useState('all');
  const qc = useQueryClient();

  const { data: maintenanceTasks = [], isLoading: tasksLoading } = useQuery({
    queryKey: ['maintenance-tasks', filterStatus, filterPriority, selectedVehicle],
    queryFn: async () => {
      try {
        const { data } = await api.get('/maintenance/tasks', {
          params: {
            status: filterStatus === 'all' ? undefined : filterStatus,
            priority: filterPriority === 'all' ? undefined : filterPriority,
            vehicleId: selectedVehicle === 'all' ? undefined : selectedVehicle
          }
        });
        return data.data || [];
      } catch (error) {
        return getMockMaintenanceTasks();
      }
    },
  });

  const { data: vehicles = [], isLoading: vehiclesLoading } = useQuery({
    queryKey: ['vehicles-maintenance'],
    queryFn: async () => {
      try {
        const { data } = await api.get('/vehicles');
        return data.data || [];
      } catch (error) {
        return getMockVehicles();
      }
    },
  });

  const { data: maintenanceHistory = [], isLoading: historyLoading } = useQuery({
    queryKey: ['maintenance-history'],
    queryFn: async () => {
      try {
        const { data } = await api.get('/maintenance/history', { params: { limit: 50 } });
        return data.data || [];
      } catch (error) {
        return getMockMaintenanceHistory();
      }
    },
  });

  const { data: upcomingMaintenance = [], isLoading: upcomingLoading } = useQuery({
    queryKey: ['maintenance-upcoming'],
    queryFn: async () => {
      try {
        const { data } = await api.get('/maintenance/upcoming');
        return data.data || [];
      } catch (error) {
        return getMockUpcomingMaintenance();
      }
    },
  });

  const getMockMaintenanceTasks = () => {
    return [
      {
        _id: '1',
        title: 'Oil Change - AM-3-12345',
        description: 'Regular oil change and filter replacement',
        type: 'PREVENTIVE',
        priority: 'MEDIUM',
        status: 'SCHEDULED',
        scheduledDate: new Date(Date.now() + 7 * 24 * 60 * 60 * 1000),
        vehicle: { _id: '1', plateNumber: 'AM-3-12345', model: 'Yutong ZK6122' },
        estimatedCost: 5000,
      },
      {
        _id: '2',
        title: 'Brake Inspection - AM-3-67890',
        description: 'Complete brake system inspection and pad replacement',
        type: 'CORRECTIVE',
        priority: 'HIGH',
        status: 'IN_PROGRESS',
        scheduledDate: new Date(Date.now() - 1 * 24 * 60 * 60 * 1000),
        vehicle: { _id: '2', plateNumber: 'AM-3-67890', model: 'Toyota HiAce' },
        estimatedCost: 8000,
      },
      {
        _id: '3',
        title: 'Tire Rotation - AM-3-22222',
        description: 'Quarterly tire rotation and pressure check',
        type: 'PREVENTIVE',
        priority: 'LOW',
        status: 'SCHEDULED',
        scheduledDate: new Date(Date.now() + 14 * 24 * 60 * 60 * 1000),
        vehicle: { _id: '3', plateNumber: 'AM-3-22222', model: 'King Long XMQ6120' },
        estimatedCost: 2000,
      },
      {
        _id: '4',
        title: 'Engine Diagnostic - AM-3-12345',
        description: 'Check engine light diagnostic and repair',
        type: 'CORRECTIVE',
        priority: 'CRITICAL',
        status: 'OVERDUE',
        scheduledDate: new Date(Date.now() - 3 * 24 * 60 * 60 * 1000),
        vehicle: { _id: '1', plateNumber: 'AM-3-12345', model: 'Yutong ZK6122' },
        estimatedCost: 15000,
      },
    ];
  };

  const getMockVehicles = () => {
    return [
      { _id: '1', plateNumber: 'AM-3-12345', model: 'Yutong ZK6122' },
      { _id: '2', plateNumber: 'AM-3-67890', model: 'Toyota HiAce' },
      { _id: '3', plateNumber: 'AM-3-22222', model: 'King Long XMQ6120' },
    ];
  };

  const getMockMaintenanceHistory = () => {
    return [
      {
        _id: '1',
        title: 'Oil Change - AM-3-12345',
        description: 'Regular oil change completed successfully',
        type: 'PREVENTIVE',
        completedAt: new Date(Date.now() - 30 * 24 * 60 * 60 * 1000),
        vehicle: { plateNumber: 'AM-3-12345', model: 'Yutong ZK6122' },
        duration: 2,
        actualCost: 4800,
      },
      {
        _id: '2',
        title: 'Brake Replacement - AM-3-67890',
        description: 'Front brake pads replaced',
        type: 'CORRECTIVE',
        completedAt: new Date(Date.now() - 15 * 24 * 60 * 60 * 1000),
        vehicle: { plateNumber: 'AM-3-67890', model: 'Toyota HiAce' },
        duration: 4,
        actualCost: 7500,
      },
      {
        _id: '3',
        title: 'AC Service - AM-3-22222',
        description: 'Air conditioning system service and recharge',
        type: 'PREVENTIVE',
        completedAt: new Date(Date.now() - 7 * 24 * 60 * 60 * 1000),
        vehicle: { plateNumber: 'AM-3-22222', model: 'King Long XMQ6120' },
        duration: 3,
        actualCost: 6000,
      },
    ];
  };

  const getMockUpcomingMaintenance = () => {
    return [
      {
        _id: '1',
        title: 'Oil Change - AM-3-12345',
        type: 'PREVENTIVE',
        priority: 'MEDIUM',
        scheduledDate: new Date(Date.now() + 7 * 24 * 60 * 60 * 1000),
        vehicle: { plateNumber: 'AM-3-12345' },
        estimatedCost: 5000,
      },
      {
        _id: '3',
        title: 'Tire Rotation - AM-3-22222',
        type: 'PREVENTIVE',
        priority: 'LOW',
        scheduledDate: new Date(Date.now() + 14 * 24 * 60 * 60 * 1000),
        vehicle: { plateNumber: 'AM-3-22222' },
        estimatedCost: 2000,
      },
    ];
  };

  const updateTaskStatus = useMutation({
    mutationFn: ({ taskId, status }) => api.patch(`/maintenance/tasks/${taskId}/status`, { status }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['maintenance-tasks'] });
      qc.invalidateQueries({ queryKey: ['maintenance-history'] });
    },
  });

  const scheduleMaintenance = useMutation({
    mutationFn: (task) => api.post('/maintenance/tasks', task),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['maintenance-tasks'] });
      qc.invalidateQueries({ queryKey: ['maintenance-upcoming'] });
    },
  });

  // Calculate metrics
  const overdueTasks = maintenanceTasks.filter(task => task.status === 'OVERDUE').length;
  const scheduledTasks = maintenanceTasks.filter(task => task.status === 'SCHEDULED').length;
  const inProgressTasks = maintenanceTasks.filter(task => task.status === 'IN_PROGRESS').length;
  const completedThisMonth = maintenanceHistory.filter(task => {
    const taskDate = new Date(task.completedAt);
    const now = new Date();
    return taskDate.getMonth() === now.getMonth() && taskDate.getFullYear() === now.getFullYear();
  }).length;

  const filteredTasks = maintenanceTasks.filter(task => {
    if (filterStatus !== 'all' && task.status !== filterStatus) return false;
    if (filterPriority !== 'all' && task.priority !== filterPriority) return false;
    if (selectedVehicle !== 'all' && task.vehicleId !== selectedVehicle) return false;
    return true;
  });

  return (
    <div className="space-y-6">
      <div className="section-header">
        <div>
          <h1 className="page-title flex items-center gap-2">
            <Wrench className="w-6 h-6 text-primary" />
            Maintenance Management
          </h1>
          <p className="page-subtitle">Schedule, track, and manage vehicle maintenance</p>
        </div>
        <button className="btn-primary flex items-center gap-2">
          <Plus className="w-4 h-4" />
          Schedule Maintenance
        </button>
      </div>

      {/* Key Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="card p-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs text-gray-500">Overdue Tasks</p>
              <p className="text-2xl font-bold text-red-600">{overdueTasks}</p>
              <p className="text-xs text-gray-400 mt-1">Requires immediate attention</p>
            </div>
            <div className="p-2 bg-red-100 rounded-lg">
              <AlertTriangle className="w-5 h-5 text-red-600" />
            </div>
          </div>
        </div>

        <div className="card p-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs text-gray-500">Scheduled</p>
              <p className="text-2xl font-bold text-blue-600">{scheduledTasks}</p>
              <p className="text-xs text-gray-400 mt-1">Planned maintenance</p>
            </div>
            <div className="p-2 bg-blue-100 rounded-lg">
              <Calendar className="w-5 h-5 text-blue-600" />
            </div>
          </div>
        </div>

        <div className="card p-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs text-gray-500">In Progress</p>
              <p className="text-2xl font-bold text-yellow-600">{inProgressTasks}</p>
              <p className="text-xs text-gray-400 mt-1">Currently being worked on</p>
            </div>
            <div className="p-2 bg-yellow-100 rounded-lg">
              <Settings className="w-5 h-5 text-yellow-600" />
            </div>
          </div>
        </div>

        <div className="card p-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs text-gray-500">Completed This Month</p>
              <p className="text-2xl font-bold text-green-600">{completedThisMonth}</p>
              <p className="text-xs text-gray-400 mt-1">Successfully maintained</p>
            </div>
            <div className="p-2 bg-green-100 rounded-lg">
              <CheckCircle className="w-5 h-5 text-green-600" />
            </div>
          </div>
        </div>
      </div>

      {/* Filters */}
      <div className="card p-4">
        <div className="flex flex-wrap items-center gap-4">
          <div className="flex items-center gap-2">
            <Filter className="w-4 h-4 text-gray-500" />
            <span className="text-sm font-medium">Filters:</span>
          </div>
          <select 
            value={filterStatus} 
            onChange={(e) => setFilterStatus(e.target.value)}
            className="input !w-auto text-sm"
          >
            <option value="all">All Status</option>
            <option value="SCHEDULED">Scheduled</option>
            <option value="IN_PROGRESS">In Progress</option>
            <option value="COMPLETED">Completed</option>
            <option value="OVERDUE">Overdue</option>
            <option value="CANCELLED">Cancelled</option>
          </select>
          <select 
            value={filterPriority} 
            onChange={(e) => setFilterPriority(e.target.value)}
            className="input !w-auto text-sm"
          >
            <option value="all">All Priority</option>
            <option value="LOW">Low</option>
            <option value="MEDIUM">Medium</option>
            <option value="HIGH">High</option>
            <option value="CRITICAL">Critical</option>
          </select>
          <select 
            value={selectedVehicle} 
            onChange={(e) => setSelectedVehicle(e.target.value)}
            className="input !w-auto text-sm"
          >
            <option value="all">All Vehicles</option>
            {vehicles.map(v => (
              <option key={v._id} value={v._id}>{v.plateNumber}</option>
            ))}
          </select>
        </div>
      </div>

      {/* Upcoming Maintenance */}
      {upcomingMaintenance.length > 0 && (
        <div className="card p-6">
          <h3 className="text-lg font-semibold text-sidebar mb-4 flex items-center gap-2">
            <Clock className="w-5 h-5 text-blue-500" />
            Upcoming Maintenance
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {upcomingMaintenance.slice(0, 6).map((task) => (
              <div key={task._id} className="border rounded-lg p-4 hover:shadow-md transition-shadow">
                <div className="flex items-start justify-between mb-3">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-full bg-blue-100 flex items-center justify-center">
                      <Car className="w-5 h-5 text-blue-600" />
                    </div>
                    <div>
                      <p className="font-semibold text-sidebar">{task.title}</p>
                      <p className="text-xs text-gray-500">{task.vehicle?.plateNumber}</p>
                    </div>
                  </div>
                  <span className={`px-2 py-1 rounded-full text-xs font-medium ${priorityColors[task.priority]}`}>
                    {task.priority}
                  </span>
                </div>
                
                <div className="space-y-2 text-sm">
                  <div className="flex items-center gap-2">
                    <Calendar className="w-4 h-4 text-gray-400" />
                    <span>{new Date(task.scheduledDate).toLocaleDateString()}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <Settings className="w-4 h-4 text-gray-400" />
                    <span>{task.type}</span>
                  </div>
                  {task.estimatedCost && (
                    <div className="flex items-center gap-2">
                      <span className="text-xs text-gray-500">Est. Cost:</span>
                      <span>{task.estimatedCost.toLocaleString()} ETB</span>
                    </div>
                  )}
                </div>

                <div className="mt-3 flex gap-2">
                  <button 
                    onClick={() => updateTaskStatus.mutate({ taskId: task._id, status: 'IN_PROGRESS' })}
                    className="btn-primary !py-1 !px-3 text-xs flex-1"
                  >
                    Start Now
                  </button>
                  <button className="btn-secondary !py-1 !px-3 text-xs flex-1">
                    Reschedule
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Maintenance Tasks */}
      <div className="card p-6">
        <h3 className="text-lg font-semibold text-sidebar mb-4">Maintenance Tasks</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b">
                <th className="text-left py-3 px-4">Task</th>
                <th className="text-left py-3 px-4">Vehicle</th>
                <th className="text-center py-3 px-4">Type</th>
                <th className="text-center py-3 px-4">Priority</th>
                <th className="text-center py-3 px-4">Scheduled Date</th>
                <th className="text-center py-3 px-4">Status</th>
                <th className="text-center py-3 px-4">Cost</th>
                <th className="text-left py-3 px-4">Actions</th>
              </tr>
            </thead>
            <tbody>
              {filteredTasks.map((task) => (
                <tr key={task._id} className="border-b hover:bg-gray-50">
                  <td className="py-3 px-4">
                    <div>
                      <p className="font-medium">{task.title}</p>
                      <p className="text-xs text-gray-500">{task.description}</p>
                    </div>
                  </td>
                  <td className="py-3 px-4">
                    <div>
                      <p className="font-medium">{task.vehicle?.plateNumber}</p>
                      <p className="text-xs text-gray-500">{task.vehicle?.model}</p>
                    </div>
                  </td>
                  <td className="text-center py-3 px-4">{task.type}</td>
                  <td className="text-center py-3 px-4">
                    <span className={`px-2 py-1 rounded-full text-xs font-medium ${priorityColors[task.priority]}`}>
                      {task.priority}
                    </span>
                  </td>
                  <td className="text-center py-3 px-4">
                    {new Date(task.scheduledDate).toLocaleDateString()}
                  </td>
                  <td className="text-center py-3 px-4">
                    <span className={`px-2 py-1 rounded-full text-xs font-medium ${statusColors[task.status]}`}>
                      {task.status.replace('_', ' ')}
                    </span>
                  </td>
                  <td className="text-center py-3 px-4">
                    {task.estimatedCost ? `${task.estimatedCost.toLocaleString()} ETB` : '-'}
                  </td>
                  <td className="py-3 px-4">
                    <div className="flex items-center gap-2">
                      {task.status === 'SCHEDULED' && (
                        <button 
                          onClick={() => updateTaskStatus.mutate({ taskId: task._id, status: 'IN_PROGRESS' })}
                          className="btn-primary !py-1 !px-3 text-xs"
                        >
                          Start
                        </button>
                      )}
                      {task.status === 'IN_PROGRESS' && (
                        <button 
                          onClick={() => updateTaskStatus.mutate({ taskId: task._id, status: 'COMPLETED' })}
                          className="btn-primary !py-1 !px-3 text-xs"
                        >
                          Complete
                        </button>
                      )}
                      <button className="btn-secondary !py-1 !px-3 text-xs">
                        Edit
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Maintenance History */}
      <div className="card p-6">
        <h3 className="text-lg font-semibold text-sidebar mb-4 flex items-center gap-2">
          <History className="w-5 h-5 text-gray-500" />
          Recent Maintenance History
        </h3>
        <div className="space-y-3">
          {maintenanceHistory.slice(0, 5).map((record) => (
            <div key={record._id} className="border rounded-lg p-4">
              <div className="flex items-start justify-between">
                <div className="flex items-start gap-3">
                  <div className="w-10 h-10 rounded-full bg-green-100 flex items-center justify-center">
                    <CheckCircle className="w-5 h-5 text-green-600" />
                  </div>
                  <div>
                    <p className="font-semibold text-sidebar">{record.title}</p>
                    <p className="text-sm text-gray-600 mt-1">{record.description}</p>
                    <div className="flex items-center gap-4 mt-2 text-xs text-gray-500">
                      <span>Vehicle: {record.vehicle?.plateNumber}</span>
                      <span>Completed: {new Date(record.completedAt).toLocaleDateString()}</span>
                      <span>Duration: {record.duration || 'N/A'}</span>
                      {record.actualCost && (
                        <span>Cost: {record.actualCost.toLocaleString()} ETB</span>
                      )}
                    </div>
                  </div>
                </div>
                <span className="px-2 py-1 bg-green-100 text-green-800 rounded-full text-xs font-medium">
                  COMPLETED
                </span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
