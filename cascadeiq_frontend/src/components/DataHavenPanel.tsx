import { motion } from 'framer-motion';
import { useCascadeStore } from '../store/cascadeStore';

export default function DataHavenPanel() {
    const result = useCascadeStore((s) => s.simulationResult);

    const hash = result?.datahaven_hash || '';
    const status = result?.integrations_status?.datahaven || 'idle';

    const statusColor = status === 'success' ? '#00FFAA'
        : status === 'fallback' ? '#FFB400'
            : status === 'disabled' ? '#FF5050'
                : 'rgba(255,255,255,0.3)';
    const statusLabel = status === 'success' ? 'STORED'
        : status === 'fallback' ? 'FALLBACK'
            : status === 'disabled' ? 'DISABLED'
                : status === 'not_triggered' ? 'NOT TRIGGERED'
                    : 'IDLE';

    return (
        <motion.div
            className="glass-panel p-4"
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.3, delay: 0.15 }}
            role="region"
            aria-label="DataHaven Integration Status"
        >
            <div className="flex items-center justify-between mb-3">
                <h3 className="section-header">
                    DataHaven
                </h3>
                <span className="status-pill"
                    style={{ background: `${statusColor}20`, color: statusColor }}>
                    {statusLabel}
                </span>
            </div>

            {result ? (
                <div>
                    <span className="text-[10px] block mb-1" style={{ color: 'rgba(255,255,255,0.4)' }}>Content Hash (SHA-256)</span>
                    <div className="flex items-center gap-2">
                        <span className="text-[11px] data-value break-all flex-1" style={{ color: '#AA66FF' }}>
                            {hash || '—'}
                        </span>
                        {hash && (
                            <button
                                onClick={() => navigator.clipboard.writeText(hash)}
                                className="ciq-button shrink-0 text-[10px] px-2 py-1 rounded transition-all hover:opacity-80"
                                style={{ background: 'rgba(170,102,255,0.15)', color: '#AA66FF' }}
                                aria-label="Copy DataHaven hash to clipboard"
                            >
                                Copy
                            </button>
                        )}
                    </div>
                </div>
            ) : (
                <p className="text-[11px]" style={{ color: 'rgba(255,255,255,0.3)' }}>No store data</p>
            )}
        </motion.div>
    );
}
