import { useEffect, useCallback, useState } from 'react';
import { useCascadeStore } from './store/cascadeStore';
import { useTelemetry } from './hooks/useTelemetry';
import { audioManager } from './engine/AudioManager';
import LandingScreen from './components/LandingScreen';
import MapContainer from './components/MapContainer';
import ControlPanel from './components/ControlPanel';
import MetricsPanel from './components/MetricsPanel';
import DataHavenPanel from './components/DataHavenPanel';
import ElevenLabsPanel from './components/ElevenLabsPanel';
import TelemetryStrip from './components/TelemetryStrip';
import HealthIndicator from './components/HealthIndicator';
import AdversarialPanel from './components/AdversarialPanel';
import ToastOverlay from './components/ToastOverlay';
import { motion, AnimatePresence } from 'framer-motion';

function Clock() {
  const [time, setTime] = useState(new Date());
  useEffect(() => {
    const t = setInterval(() => setTime(new Date()), 1000);
    return () => clearInterval(t);
  }, []);
  return (
    <span className="data-value text-[11px] tabular-nums" style={{ color: 'rgba(255,255,255,0.4)' }}>
      {time.toLocaleTimeString('en-US', { hour12: false })} UTC+5:30
    </span>
  );
}

export default function App() {
  const showLanding = useCascadeStore((s) => s.showLanding);
  const dismissLanding = useCascadeStore((s) => s.dismissLanding);
  const loadGraph = useCascadeStore((s) => s.loadGraph);
  const adversarialData = useCascadeStore((s) => s.adversarialData);
  const simulationResult = useCascadeStore((s) => s.simulationResult);
  const selectedNode = useCascadeStore((s) => s.selectedNode);
  const incidentId = simulationResult?.incident_id;

  // Initialize
  useEffect(() => {
    loadGraph();
    audioManager.preload();
  }, [loadGraph]);

  // WebSocket telemetry
  useTelemetry();

  const onLandingComplete = useCallback(() => {
    dismissLanding();
  }, [dismissLanding]);

  return (
    <div className="w-screen h-screen overflow-hidden relative" style={{ background: '#0B0F1A', fontFamily: 'Inter, sans-serif' }}>
      {/* Multi-layer depth background */}
      <div className="absolute inset-0 pointer-events-none z-0">
        {/* Radial light source */}
        <div className="absolute inset-0" style={{
          background: 'radial-gradient(ellipse at 30% 20%, rgba(0,255,170,0.03) 0%, transparent 50%), radial-gradient(ellipse at 80% 80%, rgba(0,170,255,0.02) 0%, transparent 50%)'
        }} />
        {/* Grid overlay */}
        <svg width="100%" height="100%" className="opacity-[0.03]">
          <defs>
            <pattern id="bg-grid" width="50" height="50" patternUnits="userSpaceOnUse">
              <path d="M 50 0 L 0 0 0 50" fill="none" stroke="#00FFAA" strokeWidth="0.5" />
            </pattern>
          </defs>
          <rect width="100%" height="100%" fill="url(#bg-grid)" />
        </svg>
      </div>

      {/* Landing screen */}
      <AnimatePresence>
        {showLanding && <LandingScreen onComplete={onLandingComplete} />}
      </AnimatePresence>

      {/* Main dashboard */}
      {!showLanding && (
        <motion.div
          className="relative z-10 w-full h-full flex flex-col"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ duration: 0.6 }}
        >
          {/* Top bar: Telemetry + Clock + Title */}
          <div className="flex items-center gap-4 px-4 py-2 shrink-0 z-20 dashboard-top-bar">
            {/* Title */}
            <div className="flex items-center gap-3 shrink-0 mr-2">
              <h1 className="text-sm font-black tracking-[0.2em] text-transparent bg-clip-text"
                style={{ backgroundImage: 'linear-gradient(135deg, #00FFAA, #00AAFF)' }}>
                CASCADEIQ
              </h1>
              <span className="text-[9px] font-semibold tracking-[0.1em] uppercase" style={{ color: 'rgba(255,255,255,0.3)' }}>
                Defense Oracle
              </span>
            </div>

            {/* Telemetry strip */}
            <div className="flex-1">
              <TelemetryStrip />
            </div>

            <Clock />
          </div>

          {/* Main content: Map + Intelligence panels */}
          <div className="flex-1 flex gap-3 px-4 pb-3 min-h-0 dashboard-layout">
            {/* Left side: Map (65%) + Controls overlay */}
            <div className="relative flex-[65] rounded-xl overflow-hidden dashboard-map"
              style={{ border: '1px solid rgba(255,255,255,0.06)' }}>
              <MapContainer />

              {/* Controls overlaid bottom-left */}
              <div className="absolute bottom-4 left-4 w-64 z-10">
                <ControlPanel />
              </div>

              {/* Selected node info overlay */}
              {selectedNode && (
                <motion.div
                  className="absolute top-4 right-4 p-3 z-10 max-w-xs glass-panel glow-border-green"
                  initial={{ opacity: 0, scale: 0.95 }}
                  animate={{ opacity: 1, scale: 1 }}
                  transition={{ duration: 0.2 }}
                >
                  <p className="text-xs font-bold" style={{ color: '#00FFAA' }}>{selectedNode.name}</p>
                  <p className="text-[10px] uppercase tracking-wider mt-0.5" style={{ color: 'rgba(255,255,255,0.4)' }}>{selectedNode.type}</p>
                  <div className="grid grid-cols-2 gap-x-4 gap-y-1 mt-2 text-[10px]">
                    <span style={{ color: 'rgba(255,255,255,0.4)' }}>ID</span>
                    <span className="data-value text-[9px]" style={{ color: 'rgba(255,255,255,0.6)' }}>{selectedNode.id}</span>
                    <span style={{ color: 'rgba(255,255,255,0.4)' }}>Capacity</span>
                    <span>{selectedNode.capacity} MW</span>
                    <span style={{ color: 'rgba(255,255,255,0.4)' }}>Load</span>
                    <span>{((selectedNode.current_load / selectedNode.capacity) * 100).toFixed(1)}%</span>
                    <span style={{ color: 'rgba(255,255,255,0.4)' }}>Population</span>
                    <span>{(selectedNode.population_served / 1e6).toFixed(1)}M</span>
                  </div>
                </motion.div>
              )}
            </div>

            {/* Right side: Intelligence panels (35%) */}
            <div className="flex-[35] flex flex-col gap-3 overflow-y-auto scrollbar-thin pr-1 dashboard-right-panel">
              {/* Incident ID banner */}
              {incidentId && (
                <motion.div
                  className="px-4 py-2 rounded-xl flex items-center gap-2"
                  style={{
                    background: 'rgba(0,170,255,0.08)',
                    border: '1px solid rgba(0,170,255,0.15)',
                  }}
                  initial={{ opacity: 0, y: -5 }}
                  animate={{ opacity: 1, y: 0 }}
                >
                  <span className="text-[10px] font-semibold tracking-wider uppercase" style={{ color: 'rgba(0,170,255,0.6)' }}>
                    INCIDENT
                  </span>
                  <span className="data-value text-[11px]" style={{ color: '#00AAFF' }}>{incidentId}</span>
                </motion.div>
              )}

              <MetricsPanel />
              <DataHavenPanel />
              <ElevenLabsPanel />

              {adversarialData && <AdversarialPanel />}
            </div>
          </div>

          {/* Bottom bar: Health */}
          <div className="px-4 pb-2 shrink-0 z-20 flex justify-end">
            <HealthIndicator />
          </div>
        </motion.div>
      )}

      <ToastOverlay />
    </div>
  );
}
