import { useEffect } from 'react';
import { motion } from 'framer-motion';
import { useCascadeStore } from '../store/cascadeStore';

const pillStyle: React.CSSProperties = {
    display: 'inline-flex',
    alignItems: 'center',
    gap: '5px',
    padding: '3px 10px',
    borderRadius: '9999px',
    background: 'rgba(255,255,255,0.04)',
    border: '1px solid rgba(255,255,255,0.06)',
    fontSize: '10px',
    fontFamily: "'JetBrains Mono','Fira Code',monospace",
    fontVariantNumeric: 'tabular-nums',
    color: 'rgba(255,255,255,0.55)',
};

function Dot({ color }: { color: string }) {
    return (
        <span
            style={{
                display: 'inline-block',
                width: 5,
                height: 5,
                borderRadius: '50%',
                background: color,
                boxShadow: `0 0 6px ${color}60`,
                flexShrink: 0,
            }}
        />
    );
}

export default function HealthIndicator() {
    const health = useCascadeStore((s) => s.healthStatus);
    const loadHealth = useCascadeStore((s) => s.loadHealth);

    useEffect(() => {
        loadHealth();
        const interval = setInterval(loadHealth, 30000);
        return () => clearInterval(interval);
    }, [loadHealth]);

    if (!health) return null;

    const ok = health.status === 'healthy';

    return (
        <motion.div
            className="glass-panel flex items-center gap-3 px-4 py-2"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ duration: 0.4, delay: 0.3 }}
            role="status"
            aria-label={`System health: ${health.status}`}
        >
            {/* Primary health dot */}
            <span
                style={{
                    display: 'inline-block',
                    width: 8,
                    height: 8,
                    borderRadius: '50%',
                    background: ok ? '#00FFAA' : '#FF5050',
                    boxShadow: `0 0 10px ${ok ? '#00FFAA50' : '#FF505050'}`,
                    flexShrink: 0,
                }}
            />

            <div className="flex items-center gap-2 flex-wrap">
                <span style={pillStyle}>
                    <Dot color="#00FFAA" />
                    {health.graph_nodes} nodes
                </span>
                <span style={pillStyle}>
                    <Dot color="#00AAFF" />
                    {health.graph_edges} edges
                </span>
                <span style={pillStyle}>
                    <Dot color="#AA66FF" />
                    {health.uptime_seconds.toFixed(0)}s up
                </span>

                {health.integrations.map((ig) => (
                    <span key={ig.name} style={pillStyle}>
                        <Dot color={ig.status === 'ok' ? '#00FFAA' : '#FF5050'} />
                        {ig.name}
                    </span>
                ))}
            </div>
        </motion.div>
    );
}
