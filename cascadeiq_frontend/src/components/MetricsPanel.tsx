import { motion } from 'framer-motion';
import { useCascadeStore } from '../store/cascadeStore';
import { useEffect, useState } from 'react';

/* ===== Animated Counter ===== */
function AnimatedCounter({
    value,
    decimals = 0,
    suffix = '',
}: {
    value: number;
    decimals?: number;
    suffix?: string;
}) {
    const [display, setDisplay] = useState(0);

    useEffect(() => {
        const diff = value - display;
        if (Math.abs(diff) < 0.01) {
            setDisplay(value);
            return;
        }
        const step = diff / 12;
        let frame = 0;
        const id = setInterval(() => {
            frame++;
            setDisplay((prev) => {
                if (frame >= 12) {
                    clearInterval(id);
                    return value;
                }
                return prev + step;
            });
        }, 40);
        return () => clearInterval(id);
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [value]);

    return (
        <span>
            {display.toFixed(decimals)}
            {suffix}
        </span>
    );
}

/* ===== SVG Arc Progress Ring ===== */
function ArcRing({
    value,
    max,
    size = 80,
    strokeWidth = 6,
    color,
    label,
    suffix = '%',
    decimals = 1,
}: {
    value: number;
    max: number;
    size?: number;
    strokeWidth?: number;
    color: string;
    label: string;
    suffix?: string;
    decimals?: number;
}) {
    const radius = (size - strokeWidth) / 2;
    const circumference = 2 * Math.PI * radius;
    const pct = Math.min(1, value / max);
    const offset = circumference * (1 - pct);

    return (
        <div className="flex flex-col items-center gap-1.5">
            <div className="relative" style={{ width: size, height: size }}>
                <svg viewBox={`0 0 ${size} ${size}`} className="arc-ring w-full h-full" style={{ filter: `drop-shadow(0 0 6px ${color}44)` }}>
                    {/* Track */}
                    <circle
                        cx={size / 2}
                        cy={size / 2}
                        r={radius}
                        className="arc-ring-track"
                        strokeWidth={strokeWidth}
                    />
                    {/* Fill */}
                    <circle
                        cx={size / 2}
                        cy={size / 2}
                        r={radius}
                        className="arc-ring-fill"
                        stroke={color}
                        strokeWidth={strokeWidth}
                        strokeDasharray={circumference}
                        strokeDashoffset={offset}
                    />
                </svg>
                {/* Center label */}
                <div className="absolute inset-0 flex items-center justify-center">
                    <span
                        className="text-sm font-bold data-value"
                        style={{ color }}
                    >
                        {value.toFixed(decimals)}{suffix}
                    </span>
                </div>
            </div>
            <span
                className="text-[9px] font-medium uppercase tracking-wider text-center"
                style={{ color: 'rgba(255,255,255,0.4)' }}
            >
                {label}
            </span>
        </div>
    );
}

/* ===== Main MetricsPanel ===== */
export default function MetricsPanel() {
    const result = useCascadeStore((s) => s.simulationResult);
    const animationPhase = useCascadeStore((s) => s.animationPhase);
    const currentWave = useCascadeStore((s) => s.currentWave);

    if (!result) {
        return (
            <div
                className="glass-panel p-4"
                role="region"
                aria-label="Cascade Metrics"
            >
                <h3 className="section-header mb-3">Cascade Metrics</h3>
                <p className="text-sm" style={{ color: 'rgba(255,255,255,0.3)' }}>
                    Run a simulation to see metrics
                </p>
            </div>
        );
    }

    const probColor =
        result.cascade_probability > 75
            ? '#FF5050'
            : result.cascade_probability > 40
                ? '#FFB400'
                : '#00FFAA';

    const metrics = [
        {
            label: 'Population Affected',
            value: result.population_affected,
            decimals: 0,
            suffix: '',
            color: '#FF8C42',
        },
        {
            label: 'Hospitals Affected',
            value: result.hospitals_affected,
            decimals: 0,
            suffix: '',
            color: '#FF5050',
        },
        {
            label: 'Cascade Depth',
            value: result.cascade_depth,
            decimals: 0,
            suffix: ' waves',
            color: '#AA66FF',
        },
        {
            label: 'Time to Collapse',
            value: result.time_to_collapse_seconds,
            decimals: 1,
            suffix: 's',
            color: '#00AAFF',
        },
    ];

    return (
        <motion.div
            className="glass-panel p-4"
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.3 }}
            role="region"
            aria-label="Cascade Metrics"
        >
            <div className="flex items-center justify-between mb-3">
                <h3 className="section-header">Cascade Metrics</h3>
                {animationPhase !== 'idle' && animationPhase !== 'complete' && (
                    <span
                        className="status-pill"
                        style={{
                            background: 'rgba(255,50,50,0.2)',
                            color: '#FF5050',
                        }}
                    >
                        <span
                            className="inline-block w-1.5 h-1.5 rounded-full animate-pulse"
                            style={{ background: '#FF5050' }}
                        />
                        WAVE {currentWave}/{result.cascade_log.length}
                    </span>
                )}
            </div>

            {/* Arc Progress Rings — top row */}
            <div className="flex justify-around items-start mb-6 pt-1">
                <ArcRing
                    value={result.cascade_probability}
                    max={100}
                    size={88}
                    strokeWidth={8}
                    color={probColor}
                    label="Cascade Probability"
                    suffix="%"
                    decimals={1}
                />
                <ArcRing
                    value={result.cascade_depth}
                    max={20}
                    size={72}
                    strokeWidth={6}
                    color="#AA66FF"
                    label="Depth"
                    suffix=""
                    decimals={0}
                />
                <ArcRing
                    value={result.time_to_collapse_seconds}
                    max={30}
                    size={72}
                    strokeWidth={6}
                    color="#00AAFF"
                    label="Collapse"
                    suffix="s"
                    decimals={1}
                />
            </div>

            {/* Detail metrics — list */}
            <div className="flex flex-col gap-4">
                {metrics.map((m, i) => (
                    <motion.div
                        key={m.label}
                        className="flex justify-between items-baseline"
                        initial={{ opacity: 0, x: 10 }}
                        animate={{ opacity: 1, x: 0 }}
                        transition={{ delay: i * 0.05 }}
                    >
                        <span
                            className="text-[11px] font-medium"
                            style={{ color: 'rgba(255,255,255,0.5)' }}
                        >
                            {m.label}
                        </span>
                        <span
                            className="text-lg font-bold data-value"
                            style={{ color: m.color }}
                        >
                            {m.label === 'Population Affected' ? (
                                <>{(m.value / 1e6).toFixed(1)}M</>
                            ) : (
                                <AnimatedCounter
                                    value={m.value}
                                    decimals={m.decimals}
                                    suffix={m.suffix}
                                />
                            )}
                        </span>
                    </motion.div>
                ))}
            </div>

            {/* Mitigation status */}
            {result.mitigation.mitigation_applied && (
                <motion.div
                    className="mt-3 pt-3"
                    style={{ borderTop: '1px solid rgba(255,255,255,0.08)' }}
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    transition={{ delay: 0.3 }}
                >
                    <div className="flex justify-between items-center">
                        <span
                            className="text-[11px] font-medium"
                            style={{ color: 'rgba(255,255,255,0.5)' }}
                        >
                            Mitigation
                        </span>
                        <span
                            className="status-pill"
                            style={{
                                background: 'rgba(0,255,170,0.15)',
                                color: '#00FFAA',
                            }}
                        >
                            {result.mitigation.mitigation_status.toUpperCase()}
                        </span>
                    </div>
                    <div className="flex justify-between mt-2.5">
                        <span
                            className="text-[10px]"
                            style={{ color: 'rgba(255,255,255,0.4)' }}
                        >
                            Nodes Stabilized
                        </span>
                        <span className="text-xs font-bold data-value" style={{ color: '#00FFAA' }}>
                            {result.mitigation.nodes_stabilized}
                        </span>
                    </div>
                    <div className="flex justify-between mt-2">
                        <span
                            className="text-[10px]"
                            style={{ color: 'rgba(255,255,255,0.4)' }}
                        >
                            MW Rerouted
                        </span>
                        <span className="text-xs font-bold data-value" style={{ color: '#00AAFF' }}>
                            {result.mitigation.megawatts_rerouted}
                        </span>
                    </div>
                </motion.div>
            )}
        </motion.div>
    );
}
