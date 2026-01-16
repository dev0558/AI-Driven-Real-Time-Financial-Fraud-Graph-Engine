'use client';

import AlertsTable from '@/components/AlertsTable';

export default function AlertsPage() {
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Fraud Alerts</h1>
          <p className="text-slate-400 mt-1">Monitor and manage fraud detection alerts</p>
        </div>
        <div className="flex items-center gap-3">
          <button className="px-4 py-2 bg-slate-700 hover:bg-slate-600 rounded-lg text-sm font-medium transition-colors">
            Export
          </button>
          <button className="px-4 py-2 bg-blue-600 hover:bg-blue-500 rounded-lg text-sm font-medium transition-colors">
            Configure Rules
          </button>
        </div>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        {[
          { label: 'New Alerts', value: 12, color: 'text-blue-400', bg: 'bg-blue-500/10' },
          { label: 'Investigating', value: 5, color: 'text-purple-400', bg: 'bg-purple-500/10' },
          { label: 'Resolved Today', value: 23, color: 'text-green-400', bg: 'bg-green-500/10' },
          { label: 'False Positives', value: 3, color: 'text-gray-400', bg: 'bg-gray-500/10' },
        ].map((stat, idx) => (
          <div key={idx} className={`card ${stat.bg}`}>
            <div className="card-body text-center">
              <p className={`text-3xl font-bold ${stat.color}`}>{stat.value}</p>
              <p className="text-sm text-slate-400 mt-1">{stat.label}</p>
            </div>
          </div>
        ))}
      </div>

      {/* Alerts Table */}
      <AlertsTable />
    </div>
  );
}
