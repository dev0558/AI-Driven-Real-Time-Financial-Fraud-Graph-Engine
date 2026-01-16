const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

// Track backend availability to avoid repeated failed requests
let backendAvailable: boolean | null = null;
let lastHealthCheck = 0;
const HEALTH_CHECK_INTERVAL = 10000; // 10 seconds

export interface Transaction {
  txn_id: string;
  source_account: string;
  dest_account?: string;
  merchant_id?: string;
  amount: number;
  currency: string;
  timestamp: string;
  device_id: string;
  ip_address: string;
  location: {
    city: string;
    country: string;
    lat: number;
    lng: number;
  };
  channel: 'web' | 'mobile' | 'pos';
}

export interface FraudScore {
  txn_id: string;
  fraud_probability: number;
  risk_level: 'LOW' | 'MEDIUM' | 'HIGH';
  contributing_factors: {
    factor: string;
    weight: number;
    description?: string;
  }[];
  model_version: string;
  inference_time_ms: number;
}

export interface HealthStatus {
  status: string;
  neo4j: string;
  redis: string;
  model_loaded: boolean;
}

export interface GraphData {
  nodes: {
    id: string;
    label: string;
    type: 'account' | 'device' | 'ip' | 'merchant' | 'transaction';
    riskScore?: number;
  }[];
  edges: {
    from: string;
    to: string;
    label?: string;
    amount?: number;
  }[];
}

async function isBackendAvailable(): Promise<boolean> {
  const now = Date.now();
  if (backendAvailable !== null && now - lastHealthCheck < HEALTH_CHECK_INTERVAL) {
    return backendAvailable;
  }

  try {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 3000);

    const response = await fetch(`${API_URL}/health`, {
      signal: controller.signal,
    });
    clearTimeout(timeoutId);

    backendAvailable = response.ok;
    lastHealthCheck = now;
    return backendAvailable;
  } catch {
    backendAvailable = false;
    lastHealthCheck = now;
    return false;
  }
}

export async function checkHealth(): Promise<HealthStatus> {
  const response = await fetch(`${API_URL}/health`);
  if (!response.ok) throw new Error('Health check failed');
  return response.json();
}

export async function ingestTransaction(txn: Transaction): Promise<{ txn_id: string; status: string }> {
  const available = await isBackendAvailable();
  if (!available) {
    // Return mock response when backend is unavailable
    return { txn_id: txn.txn_id, status: 'mock' };
  }

  const response = await fetch(`${API_URL}/api/v1/ingest`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(txn),
  });
  if (!response.ok) throw new Error('Failed to ingest transaction');
  return response.json();
}

export async function getFraudScore(txnId: string): Promise<FraudScore> {
  const available = await isBackendAvailable();
  if (!available) {
    // Return mock score when backend is unavailable
    return generateMockFraudScore(txnId);
  }

  try {
    const response = await fetch(`${API_URL}/api/v1/score/${txnId}`);
    if (!response.ok) {
      // Transaction might not exist yet (async processing), return mock
      return generateMockFraudScore(txnId);
    }
    return response.json();
  } catch {
    return generateMockFraudScore(txnId);
  }
}

export async function getGraphData(): Promise<GraphData> {
  const available = await isBackendAvailable();
  if (!available) {
    return generateMockGraphData();
  }

  try {
    const response = await fetch(`${API_URL}/api/v1/graph`);
    if (!response.ok) {
      return generateMockGraphData();
    }
    return response.json();
  } catch {
    return generateMockGraphData();
  }
}

export function getBackendStatus(): { available: boolean | null; apiUrl: string } {
  return { available: backendAvailable, apiUrl: API_URL };
}

// Generate mock data for demo purposes
export function generateMockTransaction(): Transaction {
  const accounts = ['acc-001', 'acc-002', 'acc-003', 'acc-004', 'acc-005'];
  const merchants = ['merchant-001', 'merchant-002', 'merchant-003'];
  const devices = ['device-001', 'device-002', 'device-003'];
  const cities = [
    { city: 'New York', country: 'US', lat: 40.7128, lng: -74.006 },
    { city: 'London', country: 'UK', lat: 51.5074, lng: -0.1278 },
    { city: 'Tokyo', country: 'JP', lat: 35.6762, lng: 139.6503 },
    { city: 'Moscow', country: 'RU', lat: 55.7558, lng: 37.6173 },
  ];

  const randomChoice = <T>(arr: T[]): T => arr[Math.floor(Math.random() * arr.length)];
  const location = randomChoice(cities);

  return {
    txn_id: `txn-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`,
    source_account: randomChoice(accounts),
    dest_account: Math.random() > 0.5 ? randomChoice(accounts) : undefined,
    merchant_id: Math.random() > 0.5 ? randomChoice(merchants) : undefined,
    amount: Math.round(Math.random() * 15000 * 100) / 100,
    currency: 'USD',
    timestamp: new Date().toISOString(),
    device_id: randomChoice(devices),
    ip_address: `${Math.floor(Math.random() * 255)}.${Math.floor(Math.random() * 255)}.${Math.floor(Math.random() * 255)}.${Math.floor(Math.random() * 255)}`,
    location,
    channel: randomChoice(['web', 'mobile', 'pos'] as const),
  };
}

export function generateMockFraudScore(txnId: string): FraudScore {
  const probability = Math.random();
  const riskLevel = probability >= 0.7 ? 'HIGH' : probability >= 0.4 ? 'MEDIUM' : 'LOW';

  const possibleFactors = [
    { factor: 'velocity_1h', weight: 0.25, description: 'High transaction velocity in last hour' },
    { factor: 'device_sharing', weight: 0.30, description: 'Device shared by multiple accounts' },
    { factor: 'ip_risk', weight: 0.15, description: 'Suspicious IP address pattern' },
    { factor: 'amount_pattern', weight: 0.20, description: 'Unusual transaction amount' },
    { factor: 'geo_risk', weight: 0.14, description: 'High-risk geographic location' },
  ];

  const factors = possibleFactors
    .filter(() => Math.random() > 0.5)
    .map(f => ({ ...f, weight: Math.round(f.weight * probability * 100) / 100 }))
    .sort((a, b) => b.weight - a.weight);

  return {
    txn_id: txnId,
    fraud_probability: Math.round(probability * 10000) / 10000,
    risk_level: riskLevel,
    contributing_factors: factors,
    model_version: 'v1.0.0',
    inference_time_ms: Math.round(Math.random() * 100 + 20),
  };
}

export function generateMockGraphData(): GraphData {
  const nodes: GraphData['nodes'] = [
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

  const edges: GraphData['edges'] = [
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
