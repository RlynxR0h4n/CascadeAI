import { motion } from 'framer-motion';
import { useCascadeStore } from '../store/cascadeStore';

function Gauge({ value, max, label, unit, color }: { value: number; max: number; label: string; unit: string; color: string }) {
    const pct = Math.min(100, (value / max) * 100);
    return (
        <div className="flex-1 min-w-[120px]">
            <div className="flex justify-between items-baseline mb-1">
                <span className="text-[10px] font-normal" style={{ color: 'rgba(255,255,255,0.45)' }}>{label}</span>
                <span className="text-xs data-value font-semibold tabular-nums" style={{ color }}>
                    {value.toFixed(1)}{unit}
                </span>
            </div>
            <div className="h-1.5 rounded-full overflow-hidden" style={{ background: 'rgba(255,255,255,0.06)' }}>
                <motion.div
                    className="h-full rounded-full"
                    style={{ background: color }}
                    animate={{ width: `${pct}%` }}
                    transition={{ duration: 0.6, ease: 'easeOut' }}
                />
            </div>
        </div>
    );
}

export default function TelemetryStrip() {
    const telemetry = useCascadeStore((s) => s.telemetryData);
    const wsConnected = useCascadeStore((s) => s.wsConnected);

    return (
        <motion.div
            className="glass-panel flex items-center gap-6 px-5 py-3"
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.4 }}
            role="region"
            aria-label="Live Telemetry Data"
        >
            <div className="flex items-center gap-2 shrink-0">
                <span className={`inline-block w-2 h-2 rounded-full ${wsConnected ? 'bg-green-400' : 'bg-amber-400'}`} />
                <span className="status-pill" style={{ background: wsConnected ? 'rgba(0,255,170,0.15)' : 'rgba(255,180,0,0.15)', color: wsConnected ? '#00FFAA' : '#FFB400' }}>
                    {wsConnected ? 'LIVE' : 'RECONNECTING'}
                </span>
            </div>

            {telemetry ? (
                <div className="flex gap-4 flex-1 overflow-hidden">
                    <Gauge value={telemetry.transformer_temperature} max={80} label="Transformer" unit="°C" color="#FF8C42" />
                    <Gauge value={telemetry.power_load_percent} max={100} label="Power Load" unit="%" color="#00FFAA" />
                    <Gauge value={telemetry.water_pressure} max={6} label="Water Pressure" unit=" bar" color="#00AAFF" />
                    <Gauge value={telemetry.network_latency_ms} max={80} label="Latency" unit="ms" color="#DC32DC" />
                </div>
            ) : (
                <span className="text-[11px]" style={{ color: 'rgba(255,255,255,0.3)' }}>Awaiting telemetry…</span>
            )}
        </motion.div>
    );
}
