'use client';

import { useState, useEffect, useCallback } from 'react';
import {
  generateMockTransaction,
  ingestTransaction,
  getFraudScore,
  getBackendStatus,
  Transaction,
  FraudScore,
} from '@/lib/api';

interface TransactionWithScore extends Transaction {
  score?: FraudScore;
  isLive?: boolean; // True if from real backend
}

function RiskBadge({ level }: { level: string }) {
  const classes = {
    LOW: 'badge badge-low',
    MEDIUM: 'badge badge-medium',
    HIGH: 'badge badge-high',
  }[level] || 'badge';

  return <span className={classes}>{level}</span>;
}

function formatAmount(amount: number, currency: string): string {
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: currency,
  }).format(amount);
}

function formatTime(timestamp: string): string {
  return new Date(timestamp).toLocaleTimeString('en-US', {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  });
}

export default function TransactionFeed() {
  const [transactions, setTransactions] = useState<TransactionWithScore[]>([]);
  const [isLive, setIsLive] = useState(true);
  const [backendStatus, setBackendStatus] = useState<'connected' | 'disconnected' | 'checking'>('checking');

  const processTransaction = useCallback(async (txn: Transaction) => {
    try {
      // Try to ingest to backend
      const result = await ingestTransaction(txn);
      const isLiveData = result.status !== 'mock';

      // Get fraud score (will use real or mock based on backend availability)
      const score = await getFraudScore(txn.txn_id);

      setTransactions(prev => {
        const updated = [{ ...txn, score, isLive: isLiveData }, ...prev];
        return updated.slice(0, 50); // Keep last 50
      });

      // Update backend status
      const status = getBackendStatus();
      setBackendStatus(status.available ? 'connected' : 'disconnected');
    } catch (error) {
      console.error('Error processing transaction:', error);
      setBackendStatus('disconnected');
    }
  }, []);

  useEffect(() => {
    if (!isLive) return;

    // Generate and process transactions
    const interval = setInterval(() => {
      const newTxn = generateMockTransaction();
      processTransaction(newTxn);
    }, 2000);

    return () => clearInterval(interval);
  }, [isLive, processTransaction]);

  return (
    <div className="card h-full flex flex-col">
      <div className="card-header flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span>Live Transactions</span>
          <span
            className={`text-xs px-2 py-0.5 rounded ${
              backendStatus === 'connected'
                ? 'bg-green-500/20 text-green-400'
                : backendStatus === 'disconnected'
                ? 'bg-amber-500/20 text-amber-400'
                : 'bg-slate-500/20 text-slate-400'
            }`}
            title={backendStatus === 'connected' ? 'Connected to backend API' : 'Using demo mode (backend unavailable)'}
          >
            {backendStatus === 'connected' ? 'API' : backendStatus === 'disconnected' ? 'Demo' : '...'}
          </span>
        </div>
        <button
          onClick={() => setIsLive(!isLive)}
          className={`px-3 py-1 rounded text-sm ${
            isLive ? 'bg-green-500/20 text-green-400' : 'bg-slate-600 text-slate-300'
          }`}
        >
          {isLive ? '● Live' : '○ Paused'}
        </button>
      </div>
      <div className="card-body flex-1 overflow-auto">
        {transactions.length === 0 ? (
          <div className="text-slate-400 text-center py-8">
            Waiting for transactions...
          </div>
        ) : (
          <div className="space-y-2">
            {transactions.map((txn) => (
              <div
                key={txn.txn_id}
                className={`p-3 rounded-lg border transition-all ${
                  txn.score?.risk_level === 'HIGH'
                    ? 'bg-red-500/10 border-red-500/30'
                    : txn.score?.risk_level === 'MEDIUM'
                    ? 'bg-amber-500/10 border-amber-500/30'
                    : 'bg-slate-700/50 border-slate-600'
                }`}
              >
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm text-slate-400 font-mono">
                    {txn.txn_id.slice(0, 20)}...
                  </span>
                  <div className="flex items-center gap-2">
                    {txn.score && <RiskBadge level={txn.score.risk_level} />}
                    <span className="text-xs text-slate-500">{formatTime(txn.timestamp)}</span>
                  </div>
                </div>
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2 text-sm">
                    <span className="text-blue-400">{txn.source_account}</span>
                    <span className="text-slate-500">→</span>
                    <span className="text-green-400">
                      {txn.dest_account || txn.merchant_id || 'N/A'}
                    </span>
                  </div>
                  <span className="font-semibold">{formatAmount(txn.amount, txn.currency)}</span>
                </div>
                {txn.score && txn.score.fraud_probability > 0.3 && (
                  <div className="mt-2 pt-2 border-t border-slate-600">
                    <div className="flex items-center justify-between text-sm">
                      <span className="text-slate-400">Fraud Probability</span>
                      <span className={`font-mono ${
                        txn.score.fraud_probability >= 0.7 ? 'text-red-400' :
                        txn.score.fraud_probability >= 0.4 ? 'text-amber-400' : 'text-slate-300'
                      }`}>
                        {(txn.score.fraud_probability * 100).toFixed(1)}%
                      </span>
                    </div>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
