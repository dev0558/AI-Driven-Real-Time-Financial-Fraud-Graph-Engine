'use client';

import GraphVisualization from '@/components/GraphVisualization';

export default function GraphExplorer() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Graph Explorer</h1>
        <p className="text-slate-400 mt-1">Explore entity relationships and fraud rings</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Sidebar */}
        <div className="space-y-4">
          <div className="card">
            <div className="card-header">Search</div>
            <div className="card-body">
              <input
                type="text"
                placeholder="Search accounts, devices..."
                className="w-full bg-slate-700 border border-slate-600 rounded-lg px-3 py-2 text-sm"
              />
            </div>
          </div>

          <div className="card">
            <div className="card-header">Filters</div>
            <div className="card-body space-y-3">
              <label className="flex items-center gap-2 text-sm">
                <input type="checkbox" defaultChecked className="rounded bg-slate-700 border-slate-600" />
                <span>Accounts</span>
              </label>
              <label className="flex items-center gap-2 text-sm">
                <input type="checkbox" defaultChecked className="rounded bg-slate-700 border-slate-600" />
                <span>Devices</span>
              </label>
              <label className="flex items-center gap-2 text-sm">
                <input type="checkbox" defaultChecked className="rounded bg-slate-700 border-slate-600" />
                <span>IP Addresses</span>
              </label>
              <label className="flex items-center gap-2 text-sm">
                <input type="checkbox" defaultChecked className="rounded bg-slate-700 border-slate-600" />
                <span>Merchants</span>
              </label>
            </div>
          </div>

          <div className="card">
            <div className="card-header">Risk Filter</div>
            <div className="card-body">
              <input
                type="range"
                min="0"
                max="100"
                defaultValue="50"
                className="w-full"
              />
              <div className="flex justify-between text-xs text-slate-400 mt-1">
                <span>0%</span>
                <span>50%</span>
                <span>100%</span>
              </div>
            </div>
          </div>

          <div className="card">
            <div className="card-header">Detected Rings</div>
            <div className="card-body space-y-2">
              {[
                { id: 'ring-001', size: 5, risk: 0.92 },
                { id: 'ring-002', size: 3, risk: 0.78 },
                { id: 'ring-003', size: 7, risk: 0.95 },
              ].map((ring) => (
                <button
                  key={ring.id}
                  className="w-full text-left p-2 bg-slate-700/50 hover:bg-slate-700 rounded-lg text-sm transition-colors"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-mono">{ring.id}</span>
                    <span className={`text-xs ${ring.risk >= 0.9 ? 'text-red-400' : 'text-amber-400'}`}>
                      {(ring.risk * 100).toFixed(0)}%
                    </span>
                  </div>
                  <div className="text-xs text-slate-400">{ring.size} accounts</div>
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Main Graph */}
        <div className="lg:col-span-3 h-[700px]">
          <GraphVisualization />
        </div>
      </div>
    </div>
  );
}
