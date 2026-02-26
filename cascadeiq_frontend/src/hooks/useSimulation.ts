import { useCallback, useRef, useEffect } from 'react';
import { useCascadeStore } from '../store/cascadeStore';
import { runCascadeAnimation } from '../engine/AnimationEngine';
import { audioManager } from '../engine/AudioManager';

export function useSimulation() {
    const runSimulation = useCascadeStore((s) => s.runSimulation);
    const simulationRunning = useCascadeStore((s) => s.simulationRunning);
    const simulationResult = useCascadeStore((s) => s.simulationResult);
    const animationPhase = useCascadeStore((s) => s.animationPhase);
    const resetSimulation = useCascadeStore((s) => s.resetSimulation);

    // AbortController ref — allows cancelling in-flight animation
    const abortRef = useRef<AbortController | null>(null);

    // Cleanup on unmount — cancel any running animation
    useEffect(() => {
        return () => {
            abortRef.current?.abort();
            audioManager.abort();
        };
    }, []);

    const simulate = useCallback(
        async (nodeId: string) => {
            // Cancel any previous in-flight animation + audio
            abortRef.current?.abort();
            audioManager.abort();

            await runSimulation(nodeId);

            // After data arrives, the store sets animationPhase to 'cascading'
            const result = useCascadeStore.getState().simulationResult;
            if (result) {
                // Create new AbortController for this animation
                const controller = new AbortController();
                abortRef.current = controller;

                await runCascadeAnimation(result, controller.signal);
            }
        },
        [runSimulation]
    );

    const reset = useCallback(() => {
        abortRef.current?.abort();
        audioManager.abort();
        resetSimulation();
    }, [resetSimulation]);

    return {
        simulate,
        reset,
        simulationRunning,
        simulationResult,
        animationPhase,
    };
}
