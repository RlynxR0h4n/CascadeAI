import { useCascadeStore } from '../store/cascadeStore';
import { useSimulation } from '../hooks/useSimulation';
import { motion } from 'framer-motion';

const QUICK_SCENARIOS = [
    { id: 'nagarjuna_sagar_dam', label: 'Nagarjuna Sagar' },
    { id: 'vijayawada_substation', label: 'Vijayawada Thermal' },
    { id: 'hyderabad_main_substation', label: 'Hyderabad Grid' },
    { id: 'ramagundam_thermal', label: 'Ramagundam Thermal' },
];

export default function ControlPanel() {
    const { simulate, reset, simulationRunning } = useSimulation();
    const loadAdversarial = useCascadeStore((s) => s.loadAdversarial);
    const adversarialLoading = useCascadeStore((s) => s.adversarialLoading);
    const selectedNode = useCascadeStore((s) => s.selectedNode);
    const animationPhase = useCascadeStore((s) => s.animationPhase);

    const isDisabled =
        simulationRunning ||
        (animationPhase !== 'idle' && animationPhase !== 'complete');

    return (
        <motion.div
            className="glass-panel flex flex-col gap-3 p-4 dashboard-controls-overlay"
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.4 }}
            role="toolbar"
            aria-label="Simulation Controls"
        >
            <h3 className="section-header mb-1">Scenario Controls</h3>

            {/* Quick scenario buttons */}
            {QUICK_SCENARIOS.map((s) => (
                <button
                    key={s.id}
                    disabled={isDisabled}
                    onClick={() => simulate(s.id)}
                    aria-label={`Simulate cascade from ${s.label}`}
                    className="ciq-button relative w-full px-4 py-2.5 text-sm font-semibold text-left transition-all duration-200 group"
                    style={{
                        background: isDisabled
                            ? 'rgba(255,255,255,0.03)'
                            : 'linear-gradient(135deg, rgba(0,255,170,0.1), rgba(0,170,255,0.1))',
                        border: '1px solid rgba(0,255,170,0.15)',
                        color: isDisabled ? 'rgba(255,255,255,0.3)' : '#E0E0E0',
                    }}
                >
                    <span className="flex items-center gap-2">
                        <span style={{ color: '#00FFAA' }}>⚡</span>
                        Simulate {s.label}
                    </span>
                    {simulationRunning && (
                        <span className="absolute right-3 top-1/2 -translate-y-1/2">
                            <span
                                className="inline-block w-3 h-3 border-2 border-t-transparent rounded-full animate-spin"
                                style={{
                                    borderColor: '#00FFAA',
                                    borderTopColor: 'transparent',
                                }}
                            />
                        </span>
                    )}
                </button>
            ))}

            {/* Selected node simulate */}
            {selectedNode && (
                <button
                    disabled={isDisabled}
                    onClick={() => simulate(selectedNode.id)}
                    aria-label={`Simulate cascade from selected node ${selectedNode.name}`}
                    className="ciq-button w-full px-4 py-2.5 text-sm font-semibold transition-all"
                    style={{
                        background:
                            'linear-gradient(135deg, rgba(255,180,0,0.15), rgba(255,100,0,0.1))',
                        border: '1px solid rgba(255,180,0,0.3)',
                        color: '#FFB400',
                    }}
                >
                    ⚡ Simulate: {selectedNode.name}
                </button>
            )}

            <div
                className="w-full h-px my-1"
                style={{ background: 'rgba(255,255,255,0.08)' }}
            />

            {/* Adversarial */}
            <button
                disabled={adversarialLoading || isDisabled}
                onClick={loadAdversarial}
                aria-label="Run adversarial vulnerability analysis"
                className="ciq-button w-full px-4 py-2.5 text-sm font-semibold transition-all"
                style={{
                    background:
                        'linear-gradient(135deg, rgba(220,50,220,0.1), rgba(150,0,255,0.1))',
                    border: '1px solid rgba(220,50,220,0.2)',
                    color: adversarialLoading ? 'rgba(255,255,255,0.3)' : '#DC32DC',
                }}
            >
                {adversarialLoading ? '⏳ Analyzing...' : '🎯 Adversarial Analysis'}
            </button>

            {/* Reset */}
            <button
                onClick={reset}
                aria-label="Reset simulation and clear state"
                className="ciq-button w-full px-4 py-2.5 text-sm font-semibold transition-all"
                style={{
                    background: 'rgba(255,255,255,0.04)',
                    border: '1px solid rgba(255,255,255,0.1)',
                    color: 'rgba(255,255,255,0.5)',
                }}
            >
                ↻ Reset System
            </button>
        </motion.div>
    );
}
