'use client';

import { FraudScore } from '@/lib/api';

interface FraudScoreCardProps {
  score: FraudScore | null;
}

function ScoreGauge({ value }: { value: number }) {
  const percentage = value * 100;
  const color = percentage >= 70 ? '#ef4444' : percentage >= 40 ? '#f59e0b' : '#22c55e';
  const circumference = 2 * Math.PI * 45;
  const strokeDashoffset = circumference - (percentage / 100) * circumference;

  return (
    <div className="relative w-32 h-32">
      <svg className="w-full h-full transform -rotate-90" viewBox="0 0 100 100">
        <circle
          cx="50"
          cy="50"
          r="45"
          fill="none"
          stroke="#334155"
          strokeWidth="8"
        />
        <circle
          cx="50"
          cy="50"
          r="45"
          fill="none"
          stroke={color}
          strokeWidth="8"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={strokeDashoffset}
          className="transition-all duration-500"
        />
      </svg>
      <div className="absolute inset-0 flex items-center justify-center">
        <span className="text-2xl font-bold" style={{ color }}>
          {percentage.toFixed(0)}%
        </span>
      </div>
    </div>
  );
}

export default function FraudScoreCard({ score }: FraudScoreCardProps) {
  if (!score) {
    return (
      <div className="card">
        <div className="card-header">Fraud Analysis</div>
        <div className="card-body text-center text-slate-400 py-12">
          Select a transaction to view analysis
        </div>
      </div>
    );
  }

  return (
    <div className="card">
      <div className="card-header flex items-center justify-between">
        <span>Fraud Analysis</span>
        <span className="text-xs text-slate-400 font-mono">{score.model_version}</span>
      </div>
      <div className="card-body">
        <div className="flex items-center justify-center mb-6">
          <ScoreGauge value={score.fraud_probability} />
        </div>

        <div className="text-center mb-6">
          <span className={`badge ${
            score.risk_level === 'HIGH' ? 'badge-high' :
            score.risk_level === 'MEDIUM' ? 'badge-medium' : 'badge-low'
          } text-sm px-4 py-1`}>
            {score.risk_level} RISK
          </span>
        </div>

        <div className="space-y-3">
          <h4 className="text-sm font-semibold text-slate-300">Contributing Factors</h4>
          {score.contributing_factors.length === 0 ? (
            <p className="text-sm text-slate-400">No significant risk factors detected</p>
          ) : (
            score.contributing_factors.map((factor, idx) => (
              <div key={idx} className="bg-slate-700/50 rounded-lg p-3">
                <div className="flex items-center justify-between mb-1">
                  <span className="text-sm font-medium text-slate-200">
                    {factor.factor.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}
                  </span>
                  <span className="text-sm font-mono text-slate-400">
                    {(factor.weight * 100).toFixed(0)}%
                  </span>
                </div>
                {factor.description && (
                  <p className="text-xs text-slate-400">{factor.description}</p>
                )}
                <div className="mt-2 bg-slate-600 rounded-full h-1.5">
                  <div
                    className="bg-blue-500 h-1.5 rounded-full transition-all duration-300"
                    style={{ width: `${Math.min(factor.weight * 100 * 3, 100)}%` }}
                  />
                </div>
              </div>
            ))
          )}
        </div>

        <div className="mt-4 pt-4 border-t border-slate-700 text-xs text-slate-400 text-center">
          Inference time: {score.inference_time_ms.toFixed(1)}ms
        </div>
      </div>
    </div>
  );
}
