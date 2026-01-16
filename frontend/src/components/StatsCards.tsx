'use client';

import { useState, useEffect } from 'react';

interface StatCardProps {
  title: string;
  value: string | number;
  change?: string;
  changeType?: 'positive' | 'negative' | 'neutral';
  icon: React.ReactNode;
}

function StatCard({ title, value, change, changeType = 'neutral', icon }: StatCardProps) {
  const changeColors = {
    positive: 'text-green-400',
    negative: 'text-red-400',
    neutral: 'text-slate-400',
  };

  return (
    <div className="card">
      <div className="card-body">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-sm text-slate-400">{title}</p>
            <p className="text-2xl font-bold mt-1">{value}</p>
            {change && (
              <p className={`text-xs mt-1 ${changeColors[changeType]}`}>
                {change}
              </p>
            )}
          </div>
          <div className="w-12 h-12 bg-slate-700 rounded-lg flex items-center justify-center text-blue-400">
            {icon}
          </div>
        </div>
      </div>
    </div>
  );
}

export default function StatsCards() {
  const [stats, setStats] = useState({
    totalTransactions: 0,
    highRiskAlerts: 0,
    fraudRingsDetected: 0,
    avgResponseTime: 0,
  });

  useEffect(() => {
    // Simulate updating stats
    const interval = setInterval(() => {
      setStats(prev => ({
        totalTransactions: prev.totalTransactions + Math.floor(Math.random() * 5),
        highRiskAlerts: prev.highRiskAlerts + (Math.random() > 0.8 ? 1 : 0),
        fraudRingsDetected: Math.floor(Math.random() * 5) + 2,
        avgResponseTime: Math.round((Math.random() * 50 + 30) * 10) / 10,
      }));
    }, 3000);

    return () => clearInterval(interval);
  }, []);

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
      <StatCard
        title="Total Transactions"
        value={stats.totalTransactions.toLocaleString()}
        change="+12% from yesterday"
        changeType="positive"
        icon={
          <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" />
          </svg>
        }
      />
      <StatCard
        title="High Risk Alerts"
        value={stats.highRiskAlerts}
        change={stats.highRiskAlerts > 5 ? 'Elevated activity' : 'Normal activity'}
        changeType={stats.highRiskAlerts > 5 ? 'negative' : 'neutral'}
        icon={
          <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
          </svg>
        }
      />
      <StatCard
        title="Fraud Rings Detected"
        value={stats.fraudRingsDetected}
        change="Active investigations"
        changeType="neutral"
        icon={
          <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z" />
          </svg>
        }
      />
      <StatCard
        title="Avg Response Time"
        value={`${stats.avgResponseTime}ms`}
        change="Within SLA"
        changeType="positive"
        icon={
          <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
        }
      />
    </div>
  );
}
