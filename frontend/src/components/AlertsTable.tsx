'use client';

import { useState, useEffect } from 'react';

interface Alert {
  id: string;
  timestamp: string;
  type: 'HIGH_RISK_TXN' | 'NEW_RING' | 'THRESHOLD_BREACH';
  severity: 'critical' | 'high' | 'medium';
  message: string;
  txnId?: string;
  status: 'new' | 'acknowledged' | 'investigating' | 'resolved' | 'false_positive';
}

function generateMockAlerts(): Alert[] {
  const types: Alert['type'][] = ['HIGH_RISK_TXN', 'NEW_RING', 'THRESHOLD_BREACH'];
  const severities: Alert['severity'][] = ['critical', 'high', 'medium'];
  const statuses: Alert['status'][] = ['new', 'acknowledged', 'investigating', 'resolved', 'false_positive'];

  return Array.from({ length: 10 }, (_, i) => ({
    id: `alert-${Date.now()}-${i}`,
    timestamp: new Date(Date.now() - Math.random() * 3600000).toISOString(),
    type: types[Math.floor(Math.random() * types.length)],
    severity: severities[Math.floor(Math.random() * severities.length)],
    message: [
      'High-risk transaction detected with fraud probability 92%',
      'New fraud ring identified with 5 connected accounts',
      'Account velocity threshold exceeded (25 txns/hour)',
      'Suspicious device sharing pattern detected',
      'Multiple structuring transactions detected',
    ][Math.floor(Math.random() * 5)],
    txnId: `txn-${Math.random().toString(36).substr(2, 9)}`,
    status: statuses[Math.floor(Math.random() * statuses.length)],
  }));
}

const severityStyles = {
  critical: 'bg-red-500/20 text-red-400 border-red-500/30',
  high: 'bg-orange-500/20 text-orange-400 border-orange-500/30',
  medium: 'bg-amber-500/20 text-amber-400 border-amber-500/30',
};

const statusStyles = {
  new: 'bg-blue-500/20 text-blue-400',
  acknowledged: 'bg-slate-500/20 text-slate-400',
  investigating: 'bg-purple-500/20 text-purple-400',
  resolved: 'bg-green-500/20 text-green-400',
  false_positive: 'bg-gray-500/20 text-gray-400',
};

export default function AlertsTable() {
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [filter, setFilter] = useState<string>('all');

  useEffect(() => {
    setAlerts(generateMockAlerts());

    // Simulate new alerts coming in
    const interval = setInterval(() => {
      if (Math.random() > 0.7) {
        const newAlert: Alert = {
          id: `alert-${Date.now()}`,
          timestamp: new Date().toISOString(),
          type: 'HIGH_RISK_TXN',
          severity: Math.random() > 0.5 ? 'critical' : 'high',
          message: 'New high-risk transaction detected',
          txnId: `txn-${Math.random().toString(36).substr(2, 9)}`,
          status: 'new',
        };
        setAlerts(prev => [newAlert, ...prev].slice(0, 20));
      }
    }, 5000);

    return () => clearInterval(interval);
  }, []);

  const filteredAlerts = filter === 'all'
    ? alerts
    : alerts.filter(a => a.status === filter);

  const updateStatus = (alertId: string, newStatus: Alert['status']) => {
    setAlerts(prev =>
      prev.map(a => a.id === alertId ? { ...a, status: newStatus } : a)
    );
  };

  return (
    <div className="card">
      <div className="card-header flex items-center justify-between">
        <span>Fraud Alerts</span>
        <select
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          className="bg-slate-700 border border-slate-600 rounded px-2 py-1 text-sm"
        >
          <option value="all">All Alerts</option>
          <option value="new">New</option>
          <option value="acknowledged">Acknowledged</option>
          <option value="investigating">Investigating</option>
          <option value="resolved">Resolved</option>
        </select>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full">
          <thead>
            <tr className="border-b border-slate-700 text-left text-sm text-slate-400">
              <th className="px-4 py-3">Time</th>
              <th className="px-4 py-3">Severity</th>
              <th className="px-4 py-3">Type</th>
              <th className="px-4 py-3">Message</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">Actions</th>
            </tr>
          </thead>
          <tbody>
            {filteredAlerts.map((alert) => (
              <tr
                key={alert.id}
                className={`border-b border-slate-700/50 hover:bg-slate-700/30 ${
                  alert.status === 'new' ? 'bg-slate-800/50' : ''
                }`}
              >
                <td className="px-4 py-3 text-sm text-slate-300">
                  {new Date(alert.timestamp).toLocaleTimeString()}
                </td>
                <td className="px-4 py-3">
                  <span className={`badge ${severityStyles[alert.severity]}`}>
                    {alert.severity}
                  </span>
                </td>
                <td className="px-4 py-3 text-sm text-slate-300 font-mono">
                  {alert.type}
                </td>
                <td className="px-4 py-3 text-sm text-slate-300 max-w-xs truncate">
                  {alert.message}
                </td>
                <td className="px-4 py-3">
                  <span className={`badge ${statusStyles[alert.status]}`}>
                    {alert.status.replace('_', ' ')}
                  </span>
                </td>
                <td className="px-4 py-3">
                  <div className="flex items-center gap-2">
                    {alert.status === 'new' && (
                      <button
                        onClick={() => updateStatus(alert.id, 'acknowledged')}
                        className="text-xs px-2 py-1 bg-slate-600 hover:bg-slate-500 rounded"
                      >
                        Ack
                      </button>
                    )}
                    {alert.status === 'acknowledged' && (
                      <button
                        onClick={() => updateStatus(alert.id, 'investigating')}
                        className="text-xs px-2 py-1 bg-purple-600 hover:bg-purple-500 rounded"
                      >
                        Investigate
                      </button>
                    )}
                    {alert.status === 'investigating' && (
                      <>
                        <button
                          onClick={() => updateStatus(alert.id, 'resolved')}
                          className="text-xs px-2 py-1 bg-green-600 hover:bg-green-500 rounded"
                        >
                          Resolve
                        </button>
                        <button
                          onClick={() => updateStatus(alert.id, 'false_positive')}
                          className="text-xs px-2 py-1 bg-gray-600 hover:bg-gray-500 rounded"
                        >
                          False +
                        </button>
                      </>
                    )}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {filteredAlerts.length === 0 && (
          <div className="text-center py-8 text-slate-400">
            No alerts matching the filter
          </div>
        )}
      </div>
    </div>
  );
}
