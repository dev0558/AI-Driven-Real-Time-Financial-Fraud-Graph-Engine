'use client';

import { useState } from 'react';
import StatsCards from '@/components/StatsCards';
import TransactionFeed from '@/components/TransactionFeed';
import FraudScoreCard from '@/components/FraudScoreCard';
import GraphVisualization from '@/components/GraphVisualization';
import { useMockWebSocket } from '@/hooks/useWebSocket';
import { generateMockFraudScore, FraudScore } from '@/lib/api';

export default function Dashboard() {
  const [selectedScore, setSelectedScore] = useState<FraudScore | null>(null);
  const { isConnected, lastMessage } = useMockWebSocket((message) => {
    // Handle incoming high-risk alerts
    if (message.event_type === 'HIGH_RISK_TXN') {
      // Could show a toast notification here
      console.log('High risk transaction detected:', message.data);
    }
  });

  // Demo: Select a random transaction score
  const handleSelectTransaction = () => {
    const score = generateMockFraudScore(`txn-${Date.now()}`);
    setSelectedScore(score);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Fraud Detection Dashboard</h1>
          <p className="text-slate-400 mt-1">Real-time monitoring and analysis</p>
        </div>
        <div className="flex items-center gap-4">
          <div className={`flex items-center gap-2 px-3 py-1.5 rounded-full text-sm ${
            isConnected ? 'bg-green-500/20 text-green-400' : 'bg-red-500/20 text-red-400'
          }`}>
            <span className={`w-2 h-2 rounded-full ${isConnected ? 'bg-green-400' : 'bg-red-400'}`}></span>
            {isConnected ? 'Connected' : 'Disconnected'}
          </div>
          <button
            onClick={handleSelectTransaction}
            className="px-4 py-2 bg-blue-600 hover:bg-blue-500 rounded-lg text-sm font-medium transition-colors"
          >
            Analyze Sample
          </button>
        </div>
      </div>

      {/* Stats Row */}
      <StatsCards />

      {/* Main Content Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Transaction Feed */}
        <div className="lg:col-span-1 h-[500px]">
          <TransactionFeed />
        </div>

        {/* Graph Visualization */}
        <div className="lg:col-span-2 h-[500px]">
          <GraphVisualization />
        </div>
      </div>

      {/* Bottom Section */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-1">
          <FraudScoreCard score={selectedScore} />
        </div>
        <div className="lg:col-span-2">
          <div className="card h-full">
            <div className="card-header">Recent High-Risk Patterns</div>
            <div className="card-body">
              <div className="space-y-3">
                {[
                  { pattern: 'Device Sharing Ring', accounts: 5, risk: 0.92 },
                  { pattern: 'Velocity Abuse', accounts: 1, risk: 0.88 },
                  { pattern: 'Structuring Pattern', accounts: 3, risk: 0.85 },
                  { pattern: 'Geographic Anomaly', accounts: 2, risk: 0.78 },
                ].map((item, idx) => (
                  <div key={idx} className="flex items-center justify-between p-3 bg-slate-700/50 rounded-lg">
                    <div>
                      <p className="font-medium">{item.pattern}</p>
                      <p className="text-sm text-slate-400">{item.accounts} account(s) involved</p>
                    </div>
                    <div className={`text-lg font-bold ${
                      item.risk >= 0.85 ? 'text-red-400' : 'text-amber-400'
                    }`}>
                      {(item.risk * 100).toFixed(0)}%
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
