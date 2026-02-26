import { motion } from 'framer-motion';
import { useCascadeStore } from '../store/cascadeStore';

export default function AdversarialPanel() {
    const data = useCascadeStore((s) => s.adversarialData);

    if (!data) return null;

    return (
        <motion.div
            className="glass-panel glow-border-amber p-4"
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.3 }}
            role="region"
            aria-label="Adversarial Vulnerability Analysis"
        >
            <div className="flex items-center justify-between mb-3">
                <h3 className="text-xs font-bold tracking-[0.2em] uppercase" style={{ color: '#FFB400' }}>
                    🎯 Adversarial Vulnerabilities
                </h3>
                {data.from_cache && (
                    <span className="status-pill" style={{ background: 'rgba(255,255,255,0.05)', color: 'rgba(255,255,255,0.3)' }}>
                        CACHED
                    </span>
                )}
            </div>

            <div className="flex flex-col gap-2">
                {data.top_critical_nodes.map((node, i) => (
                    <motion.div
                        key={node.node_id}
                        className="p-3 rounded-lg"
                        style={{
                            background: i < 3
                                ? `rgba(255,180,0,${0.08 - i * 0.02})`
                                : 'rgba(255,255,255,0.02)',
                            border: i < 3
                                ? '1px solid rgba(255,180,0,0.15)'
                                : '1px solid rgba(255,255,255,0.05)',
                        }}
                        initial={{ opacity: 0, x: 10 }}
                        animate={{ opacity: 1, x: 0 }}
                        transition={{ delay: i * 0.08 }}
                    >
                        <div className="flex items-center justify-between mb-1">
                            <span className="text-[11px] font-semibold" style={{ color: i < 3 ? '#FFB400' : 'rgba(255,255,255,0.6)' }}>
                                #{i + 1} {node.node_name}
                            </span>
                            <span className="text-xs font-bold data-value" style={{ color: '#FF8C42' }}>
                                {node.impact_score.toFixed(2)}
                            </span>
                        </div>
                        <div className="flex gap-4 text-[10px]" style={{ color: 'rgba(255,255,255,0.4)' }}>
                            <span>Pop: {(node.population_affected / 1e6).toFixed(1)}M</span>
                            <span>Hospitals: {node.hospitals_affected}</span>
                            <span>Depth: {node.cascade_depth}</span>
                            <span>Failed: {node.total_failed_nodes}</span>
                        </div>
                    </motion.div>
                ))}
            </div>
        </motion.div>
    );
}
