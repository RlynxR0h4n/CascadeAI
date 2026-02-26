import type {
    GraphStateModel,
    CascadeResponse,
    AdversarialResponse,
    HealthCheckResponse,
} from '../types/models';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

async function handleResponse<T>(res: Response): Promise<T> {
    if (!res.ok) {
        const body = await res.text().catch(() => '');
        throw new Error(`API ${res.status}: ${body || res.statusText}`);
    }
    return res.json();
}

export async function fetchGraph(): Promise<GraphStateModel> {
    const res = await fetch(`${API_BASE}/graph`);
    return handleResponse<GraphStateModel>(res);
}

export async function simulateCascade(nodeId: string): Promise<CascadeResponse> {
    const res = await fetch(`${API_BASE}/simulate/${nodeId}`, { method: 'POST' });
    return handleResponse<CascadeResponse>(res);
}

export async function fetchAdversarial(): Promise<AdversarialResponse> {
    const res = await fetch(`${API_BASE}/adversarial`);
    return handleResponse<AdversarialResponse>(res);
}

export async function fetchHealth(): Promise<HealthCheckResponse> {
    const res = await fetch(`${API_BASE}/health`);
    return handleResponse<HealthCheckResponse>(res);
}

export function getAudioUrl(path: string): string {
    return `${API_BASE}/${path}`;
}
