import type { CascadeResponse } from '../types/models';
import { useCascadeStore } from '../store/cascadeStore';
import { audioManager } from './AudioManager';
import { getAudioUrl } from '../api/cascadeApi';

const WAVE_DELAY_MS = 800;

/**
 * Abortable delay — resolves after ms, rejects if signal is aborted.
 * This prevents orphaned setTimeout callbacks from updating dead state.
 */
function abortableDelay(ms: number, signal: AbortSignal): Promise<void> {
    return new Promise((resolve, reject) => {
        if (signal.aborted) {
            reject(new DOMException('Animation aborted', 'AbortError'));
            return;
        }

        const timer = setTimeout(() => {
            resolve();
        }, ms);

        signal.addEventListener('abort', () => {
            clearTimeout(timer);
            reject(new DOMException('Animation aborted', 'AbortError'));
        }, { once: true });
    });
}

/** Track whether ambient has been started in this session */
let ambientTriggered = false;

/**
 * Run cascade animation wave-by-wave with abort support.
 * Integrates audio playback at cinematic timing points.
 *
 * @param result - The cascade simulation result to animate
 * @param signal - AbortSignal to cancel the animation mid-flight
 */
export async function runCascadeAnimation(
    result: CascadeResponse,
    signal: AbortSignal
) {
    try {
        // Initialize and start ambient on first simulation
        if (!ambientTriggered) {
            audioManager.initializeAmbient();
            audioManager.startAmbient();
            ambientTriggered = true;
        }

        // Play detection audio using dynamic path from result
        const detectionPath = result.audio_paths?.cascade_detected;
        if (detectionPath) {
            audioManager.playDetection(getAudioUrl(detectionPath));
        }

        // Animate wave by wave
        for (let i = 0; i < result.cascade_log.length; i++) {
            // Check abort before each wave
            if (signal.aborted) return;

            const wave = result.cascade_log[i];

            await abortableDelay(WAVE_DELAY_MS, signal);

            if (signal.aborted) return;
            useCascadeStore.getState().advanceWave(wave.failed_nodes);
        }

        // Mitigation phase
        if (result.mitigation.mitigation_applied) {
            if (signal.aborted) return;
            useCascadeStore.setState({ animationPhase: 'mitigating' });

            await abortableDelay(1200, signal);

            if (signal.aborted) return;

            // Find stabilized nodes from the final graph state
            const finalNodes = result.final_graph_state.nodes;
            const stabilized = finalNodes
                .filter((n) => n.status === 'healthy' && n.current_load <= n.capacity)
                .map((n) => n.id);

            useCascadeStore.getState().applyMitigation(stabilized);
        } else {
            if (signal.aborted) return;
            useCascadeStore.setState({ animationPhase: 'complete' });
        }

        // Play containment audio after mitigation with dramatic delay
        if (signal.aborted) return;
        await abortableDelay(400, signal);

        const containmentPath = result.audio_paths?.cascade_contained;
        if (containmentPath) {
            audioManager.playContainment(getAudioUrl(containmentPath));
        }
    } catch (e) {
        // AbortError is expected when animation is cancelled — swallow it
        if (e instanceof DOMException && e.name === 'AbortError') {
            return;
        }
        throw e;
    }
}
