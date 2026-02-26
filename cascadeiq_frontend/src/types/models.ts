/* ===== TypeScript Models matching backend Pydantic schemas exactly ===== */

export interface NodeModel {
    id: string;
    name: string;
    type: 'power' | 'water' | 'hospital' | 'telecom' | 'agri' | 'datacenter';
    capacity: number;
    current_load: number;
    latitude: number;
    longitude: number;
    population_served: number;
    status: 'healthy' | 'failed';
}

export interface EdgeModel {
    source: string;
    target: string;
    weight: number;
    description: string;
}

export interface GraphStateModel {
    timestamp: string;
    nodes: NodeModel[];
    edges: EdgeModel[];
    total_nodes: number;
    total_edges: number;
    system_health_percent: number;
}

export interface CascadeLogEntry {
    wave: number;
    failed_nodes: string[];
    newly_failed: number;
}

export interface MitigationResult {
    mitigation_applied: boolean;
    mitigation_status: string;
    nodes_stabilized: number;
    load_reduction_factor: number;
    megawatts_rerouted: number;
}

export interface CascadeResponse {
    incident_id: string;
    origin_node: string;
    cascade_log: CascadeLogEntry[];
    cascade_depth: number;
    cascade_probability: number;
    time_to_collapse_seconds: number;
    hospitals_affected: number;
    population_affected: number;
    final_graph_state: GraphStateModel;
    mitigation: MitigationResult;
    datahaven_hash: string;
    audio_paths: Record<string, string>;
    integrations_status: Record<string, string>;
}

export interface VulnerabilityNode {
    node_id: string;
    node_name: string;
    impact_score: number;
    population_affected: number;
    hospitals_affected: number;
    cascade_depth: number;
    total_failed_nodes: number;
}

export interface AdversarialResponse {
    top_critical_nodes: VulnerabilityNode[];
    analysis_timestamp: string;
    from_cache: boolean;
}

export interface IntegrationHealth {
    name: string;
    status: 'ok' | 'unreachable';
    fallback_enabled: boolean;
}

export interface HealthCheckResponse {
    status: string;
    timestamp: string;
    integrations: IntegrationHealth[];
    graph_nodes: number;
    graph_edges: number;
    graph_validation_ok: boolean;
    uptime_seconds: number;
}

export interface TelemetryData {
    timestamp: string;
    transformer_temperature: number;
    power_load_percent: number;
    water_pressure: number;
    network_latency_ms: number;
}

export type NodeTypeColor = Record<NodeModel['type'], string>;
