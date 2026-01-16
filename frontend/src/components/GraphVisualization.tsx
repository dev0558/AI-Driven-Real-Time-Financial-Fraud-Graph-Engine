'use client';

import { useEffect, useRef, useState } from 'react';
import { Network, DataSet } from 'vis-network/standalone';

interface GraphNode {
  id: string;
  label: string;
  type: 'account' | 'device' | 'ip' | 'merchant' | 'transaction';
  riskScore?: number;
}

interface GraphEdge {
  from: string;
  to: string;
  label?: string;
  amount?: number;
}

const nodeColors: Record<string, { background: string; border: string }> = {
  account: { background: '#3b82f6', border: '#2563eb' },
  device: { background: '#22c55e', border: '#16a34a' },
  ip: { background: '#f59e0b', border: '#d97706' },
  merchant: { background: '#8b5cf6', border: '#7c3aed' },
  transaction: { background: '#ec4899', border: '#db2777' },
};

// Generate mock graph data for demo
function generateMockGraphData(): { nodes: GraphNode[]; edges: GraphEdge[] } {
  const nodes: GraphNode[] = [
    // Accounts
    { id: 'acc-001', label: 'Account 001', type: 'account', riskScore: 0.8 },
    { id: 'acc-002', label: 'Account 002', type: 'account', riskScore: 0.3 },
    { id: 'acc-003', label: 'Account 003', type: 'account', riskScore: 0.9 },
    { id: 'acc-004', label: 'Account 004', type: 'account', riskScore: 0.2 },
    { id: 'acc-005', label: 'Account 005', type: 'account', riskScore: 0.7 },
    // Devices (shared - indicating fraud ring)
    { id: 'dev-001', label: 'Device 001', type: 'device' },
    { id: 'dev-002', label: 'Device 002', type: 'device' },
    // IPs
    { id: 'ip-001', label: '192.168.1.1', type: 'ip' },
    { id: 'ip-002', label: '10.0.0.55', type: 'ip' },
    // Merchants
    { id: 'merch-001', label: 'Merchant A', type: 'merchant' },
    { id: 'merch-002', label: 'Merchant B', type: 'merchant' },
  ];

  const edges: GraphEdge[] = [
    // Device sharing (fraud ring indicator)
    { from: 'acc-001', to: 'dev-001', label: 'uses' },
    { from: 'acc-003', to: 'dev-001', label: 'uses' },
    { from: 'acc-005', to: 'dev-001', label: 'uses' },
    { from: 'acc-002', to: 'dev-002', label: 'uses' },
    { from: 'acc-004', to: 'dev-002', label: 'uses' },
    // IP connections
    { from: 'acc-001', to: 'ip-001', label: 'connects' },
    { from: 'acc-003', to: 'ip-001', label: 'connects' },
    { from: 'acc-002', to: 'ip-002', label: 'connects' },
    // Transactions to merchants
    { from: 'acc-001', to: 'merch-001', label: '$9,500', amount: 9500 },
    { from: 'acc-003', to: 'merch-001', label: '$9,800', amount: 9800 },
    { from: 'acc-005', to: 'merch-001', label: '$9,200', amount: 9200 },
    { from: 'acc-001', to: 'acc-003', label: '$5,000', amount: 5000 },
    { from: 'acc-003', to: 'acc-005', label: '$3,000', amount: 3000 },
  ];

  return { nodes, edges };
}

export default function GraphVisualization() {
  const containerRef = useRef<HTMLDivElement>(null);
  const networkRef = useRef<Network | null>(null);
  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);

  useEffect(() => {
    if (!containerRef.current) return;

    const { nodes, edges } = generateMockGraphData();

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
  }, []);

  return (
    <div className="card h-full flex flex-col">
      <div className="card-header flex items-center justify-between">
        <span>Fraud Ring Visualization</span>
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
