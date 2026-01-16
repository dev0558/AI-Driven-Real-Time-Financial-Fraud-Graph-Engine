const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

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

export async function checkHealth(): Promise<HealthStatus> {
  const response = await fetch(`${API_URL}/health`);
  if (!response.ok) throw new Error('Health check failed');
  return response.json();
}

export async function ingestTransaction(txn: Transaction): Promise<{ txn_id: string; status: string }> {
  const response = await fetch(`${API_URL}/api/v1/ingest`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(txn),
  });
  if (!response.ok) throw new Error('Failed to ingest transaction');
  return response.json();
}

export async function getFraudScore(txnId: string): Promise<FraudScore> {
  const response = await fetch(`${API_URL}/api/v1/score/${txnId}`);
  if (!response.ok) throw new Error('Failed to get fraud score');
  return response.json();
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
