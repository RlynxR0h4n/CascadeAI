import { create } from 'zustand';
import type {
    GraphStateModel,
    CascadeResponse,
    AdversarialResponse,
    HealthCheckResponse,
    TelemetryData,
    NodeModel,
} from '../types/models';
import {
    fetchGraph,
    simulateCascade,
    fetchAdversarial,
    fetchHealth,
} from '../api/cascadeApi';

export type AnimationPhase = 'idle' | 'cascading' | 'mitigating' | 'complete';

interface CascadeState {
    // Data
    graphSnapshot: GraphStateModel | null;
    simulationResult: CascadeResponse | null;
    adversarialData: AdversarialResponse | null;
    healthStatus: HealthCheckResponse | null;
    telemetryData: TelemetryData | null;

    // UI state
    selectedNode: NodeModel | null;
    simulationRunning: boolean;
    adversarialLoading: boolean;
    animationPhase: AnimationPhase;
    currentWave: number;
    failedNodeIds: Set<string>;
    mitigatedNodeIds: Set<string>;
    audioMuted: boolean;
    volume: number;
    showLanding: boolean;
    wsConnected: boolean;
    errorMessage: string | null;
    adversarialHighlight: Set<string>;

    // Actions
    loadGraph: () => Promise<void>;
    runSimulation: (nodeId: string) => Promise<void>;
    loadAdversarial: () => Promise<void>;
    loadHealth: () => Promise<void>;
    setTelemetry: (data: TelemetryData) => void;
    selectNode: (node: NodeModel | null) => void;
    setAnimationPhase: (phase: AnimationPhase) => void;
    advanceWave: (failedIds: string[]) => void;
    applyMitigation: (stabilizedIds: string[]) => void;
    resetSimulation: () => void;
    toggleMute: () => void;
    dismissLanding: () => void;
    setWsConnected: (connected: boolean) => void;
    setError: (msg: string | null) => void;
    setVolume: (level: number) => void;
}

export const useCascadeStore = create<CascadeState>((set, get) => ({
    // Initial state
    graphSnapshot: null,
    simulationResult: null,
    adversarialData: null,
    healthStatus: null,
    telemetryData: null,
    selectedNode: null,
    simulationRunning: false,
    adversarialLoading: false,
    animationPhase: 'idle',
    currentWave: 0,
    failedNodeIds: new Set(),
    mitigatedNodeIds: new Set(),
    audioMuted: false,
    volume: 0.8,
    showLanding: true,
    wsConnected: false,
    errorMessage: null,
    adversarialHighlight: new Set(),

    // Actions
    loadGraph: async () => {
        for (let attempt = 0; attempt < 3; attempt++) {
            try {
                const data = await fetchGraph();
                set({ graphSnapshot: data, errorMessage: null });
                return;
            } catch (e: any) {
                if (attempt < 2) {
                    await new Promise(r => setTimeout(r, 2000 * (attempt + 1)));
                } else {
                    set({ errorMessage: `Failed to load graph: ${e.message}` });
                }
            }
        }
    },

    runSimulation: async (nodeId: string) => {
        if (get().simulationRunning) return;
        set({
            simulationRunning: true,
            simulationResult: null,
            animationPhase: 'idle',
            currentWave: 0,
            failedNodeIds: new Set([nodeId]),
            mitigatedNodeIds: new Set(),
            errorMessage: null,
            adversarialData: null,
            adversarialHighlight: new Set(),
        });
        try {
            const result = await simulateCascade(nodeId);
            set({
                simulationResult: result,
                simulationRunning: false,
                animationPhase: 'cascading',
            });
        } catch (e: any) {
            set({
                simulationRunning: false,
                errorMessage: `Simulation failed: ${e.message}`,
            });
        }
    },

    loadAdversarial: async () => {
        set({ adversarialLoading: true, errorMessage: null });
        try {
            const data = await fetchAdversarial();
            const highlight = new Set(data.top_critical_nodes.slice(0, 3).map(n => n.node_id));
            set({
                adversarialData: data,
                adversarialLoading: false,
                adversarialHighlight: highlight,
                simulationResult: null,
                failedNodeIds: new Set(),
                mitigatedNodeIds: new Set(),
                animationPhase: 'idle',
                currentWave: 0,
            });
        } catch (e: any) {
            set({
                adversarialLoading: false,
                errorMessage: `Adversarial analysis failed: ${e.message}`,
            });
        }
    },

    loadHealth: async () => {
        try {
            const data = await fetchHealth();
            set({ healthStatus: data, errorMessage: null });
        } catch (e: any) {
            set({ errorMessage: `Health check failed: ${e.message}` });
        }
    },

    setTelemetry: (data) => set({ telemetryData: data }),
    selectNode: (node) => set({ selectedNode: node }),
    setAnimationPhase: (phase) => set({ animationPhase: phase }),

    advanceWave: (failedIds: string[]) => {
        set((state) => {
            const newFailed = new Set(state.failedNodeIds);
            failedIds.forEach((id) => newFailed.add(id));
            return {
                failedNodeIds: newFailed,
                currentWave: state.currentWave + 1,
            };
        });
    },

    applyMitigation: (stabilizedIds: string[]) => {
        set({
            mitigatedNodeIds: new Set(stabilizedIds),
            animationPhase: 'complete',
        });
    },

    resetSimulation: () => {
        set({
            simulationResult: null,
            animationPhase: 'idle',
            currentWave: 0,
            failedNodeIds: new Set(),
            mitigatedNodeIds: new Set(),
            selectedNode: null,
            adversarialData: null,
            adversarialHighlight: new Set(),
            errorMessage: null,
        });
    },

    toggleMute: () => set((s) => ({ audioMuted: !s.audioMuted })),
    dismissLanding: () => set({ showLanding: false }),
    setWsConnected: (connected) => set({ wsConnected: connected }),
    setError: (msg) => set({ errorMessage: msg }),
    setVolume: (level) => set({ volume: Math.max(0, Math.min(1, level)) }),
}));
