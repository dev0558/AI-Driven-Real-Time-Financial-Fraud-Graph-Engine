'use client';

import { useEffect, useRef, useState, useCallback } from 'react';
import { Network, DataSet } from 'vis-network/standalone';
import { getGraphData, GraphData, getBackendStatus } from '@/lib/api';

interface GraphNode {
  id: string;
  label: string;
  type: 'account' | 'device' | 'ip' | 'merchant' | 'transaction';
  riskScore?: number;
}

const nodeColors: Record<string, { background: string; border: string }> = {
  account: { background: '#3b82f6', border: '#2563eb' },
  device: { background: '#22c55e', border: '#16a34a' },
  ip: { background: '#f59e0b', border: '#d97706' },
  merchant: { background: '#8b5cf6', border: '#7c3aed' },
  transaction: { background: '#ec4899', border: '#db2777' },
};

export default function GraphVisualization() {
  const containerRef = useRef<HTMLDivElement>(null);
  const networkRef = useRef<Network | null>(null);
  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);
  const [graphData, setGraphData] = useState<GraphData | null>(null);
  const [backendStatus, setBackendStatus] = useState<'connected' | 'disconnected' | 'loading'>('loading');

  // Fetch graph data from API
  const fetchGraphData = useCallback(async () => {
    try {
      const data = await getGraphData();
      setGraphData(data);
      const status = getBackendStatus();
      setBackendStatus(status.available ? 'connected' : 'disconnected');
    } catch (error) {
      console.error('Error fetching graph data:', error);
      setBackendStatus('disconnected');
    }
  }, []);

  // Initial fetch
  useEffect(() => {
    fetchGraphData();
  }, [fetchGraphData]);

  // Render network when data changes
  useEffect(() => {
    if (!containerRef.current || !graphData) return;

    const { nodes, edges } = graphData;

    const visNodes = new DataSet(
      nodes.map((node) => ({
        id: node.id,
        label: node.label,
        color: nodeColors[node.type],
        size: node.type === 'account' ? 25 + (node.riskScore || 0) * 20 : 20,
        borderWidth: node.riskScore && node.riskScore > 0.7 ? 3 : 1,
        font: { color: '#ffffff', size: 12 },
        title: `${node.label}\n${node.riskScore ? `Risk: ${(node.riskScore * 100).toFixed(0)}%` : ''}`,
      }))
    );

    const visEdges = new DataSet(
      edges.map((edge, idx) => ({
        id: idx,
        from: edge.from,
        to: edge.to,
        label: edge.label,
        color: { color: '#64748b', highlight: '#94a3b8' },
        width: edge.amount ? Math.min(edge.amount / 2000, 5) : 1,
        font: { color: '#94a3b8', size: 10, strokeWidth: 0 },
        arrows: edge.amount ? { to: { enabled: true, scaleFactor: 0.5 } } : undefined,
      }))
    );

    const options = {
      nodes: {
        shape: 'dot' as const,
        shadow: true,
      },
      edges: {
        smooth: {
          enabled: true,
          type: 'continuous' as const,
          roundness: 0.5,
        },
      },
      physics: {
        enabled: true,
        solver: 'forceAtlas2Based' as const,
        forceAtlas2Based: {
          gravitationalConstant: -50,
          centralGravity: 0.01,
          springLength: 100,
          springConstant: 0.08,
        },
        stabilization: {
          iterations: 100,
        },
      },
      interaction: {
        hover: true,
        tooltipDelay: 100,
      },
    };

    networkRef.current = new Network(
      containerRef.current,
      { nodes: visNodes, edges: visEdges },
      options
    );

    networkRef.current.on('click', (params) => {
      if (params.nodes.length > 0) {
        const nodeId = params.nodes[0];
        const node = nodes.find((n) => n.id === nodeId);
        setSelectedNode(node || null);
      } else {
        setSelectedNode(null);
      }
    });

    return () => {
      networkRef.current?.destroy();
    };
  }, [graphData]);

  return (
    <div className="card h-full flex flex-col">
      <div className="card-header flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span>Fraud Ring Visualization</span>
          <span
            className={`text-xs px-2 py-0.5 rounded ${
              backendStatus === 'connected'
                ? 'bg-green-500/20 text-green-400'
                : backendStatus === 'disconnected'
                ? 'bg-amber-500/20 text-amber-400'
                : 'bg-slate-500/20 text-slate-400'
            }`}
          >
            {backendStatus === 'connected' ? 'API' : backendStatus === 'disconnected' ? 'Demo' : '...'}
          </span>
          <button
            onClick={fetchGraphData}
            className="text-xs px-2 py-0.5 bg-slate-700 hover:bg-slate-600 rounded transition-colors"
            title="Refresh graph data"
          >
            Refresh
          </button>
        </div>
        <div className="flex items-center gap-4 text-xs">
          <div className="flex items-center gap-1">
            <div className="w-3 h-3 rounded-full bg-blue-500"></div>
            <span className="text-slate-400">Account</span>
          </div>
          <div className="flex items-center gap-1">
            <div className="w-3 h-3 rounded-full bg-green-500"></div>
            <span className="text-slate-400">Device</span>
          </div>
          <div className="flex items-center gap-1">
            <div className="w-3 h-3 rounded-full bg-amber-500"></div>
            <span className="text-slate-400">IP</span>
          </div>
          <div className="flex items-center gap-1">
            <div className="w-3 h-3 rounded-full bg-purple-500"></div>
            <span className="text-slate-400">Merchant</span>
          </div>
        </div>
      </div>
      <div className="flex-1 relative">
        <div ref={containerRef} className="absolute inset-0" />
        {selectedNode && (
          <div className="absolute bottom-4 left-4 bg-slate-800 border border-slate-600 rounded-lg p-3 shadow-lg">
            <h4 className="font-semibold text-sm">{selectedNode.label}</h4>
            <p className="text-xs text-slate-400 capitalize">Type: {selectedNode.type}</p>
            {selectedNode.riskScore !== undefined && (
              <p className={`text-xs mt-1 ${
                selectedNode.riskScore >= 0.7 ? 'text-red-400' :
                selectedNode.riskScore >= 0.4 ? 'text-amber-400' : 'text-green-400'
              }`}>
                Risk Score: {(selectedNode.riskScore * 100).toFixed(0)}%
              </p>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
