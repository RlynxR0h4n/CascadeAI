import { useEffect, useRef, useState } from 'react';
import { motion } from 'framer-motion';
import { useCascadeStore } from '../store/cascadeStore';
import { audioManager } from '../engine/AudioManager';

export default function ElevenLabsPanel() {
    const result = useCascadeStore((s) => s.simulationResult);
    const audioMuted = useCascadeStore((s) => s.audioMuted);
    const volume = useCascadeStore((s) => s.volume);
    const toggleMute = useCascadeStore((s) => s.toggleMute);
    const setVolume = useCascadeStore((s) => s.setVolume);
    const animationPhase = useCascadeStore((s) => s.animationPhase);
    const [isPlaying, setIsPlaying] = useState(false);
    const canvasRef = useRef<HTMLCanvasElement>(null);
    const animFrameRef = useRef<number>(undefined);

    const status = result?.integrations_status?.elevenlabs || 'idle';
    const statusColor = status === 'success' ? '#00FFAA' : status === 'fallback' ? '#FFB400' : 'rgba(255,255,255,0.3)';

    // Playback state label
    const nowPlaying =
        isPlaying && !audioMuted
            ? animationPhase === 'cascading'
                ? 'Now Playing: Detection'
                : animationPhase === 'mitigating'
                    ? 'Now Playing: Containment'
                    : animationPhase === 'complete'
                        ? 'Containment Confirmed'
                        : null
            : null;

    // Glow border when playing
    const glowBorder =
        isPlaying && !audioMuted
            ? animationPhase === 'cascading'
                ? '1px solid rgba(255, 80, 80, 0.3)'
                : '1px solid rgba(0, 255, 170, 0.3)'
            : '1px solid rgba(255, 255, 255, 0.06)';

    const glowShadow =
        isPlaying && !audioMuted
            ? animationPhase === 'cascading'
                ? '0 0 20px rgba(255, 50, 50, 0.1), 0 0 1px rgba(255, 50, 50, 0.2) inset'
                : '0 0 20px rgba(0, 255, 170, 0.1), 0 0 1px rgba(0, 255, 170, 0.2) inset'
            : undefined;

    // Waveform animation
    useEffect(() => {
        const canvas = canvasRef.current;
        if (!canvas) return;
        const ctx = canvas.getContext('2d');
        if (!ctx) return;

        const w = canvas.width;
        const h = canvas.height;
        let t = 0;

        function draw() {
            if (!ctx) return;
            ctx.clearRect(0, 0, w, h);

            if (isPlaying && !audioMuted) {
                ctx.beginPath();
                ctx.strokeStyle = animationPhase === 'cascading' ? '#FF5050' : '#00FFAA';
                ctx.lineWidth = 2;
                for (let x = 0; x < w; x++) {
                    const y = h / 2 + Math.sin((x / w) * 6 * Math.PI + t) * (h / 3) * (0.5 + 0.5 * Math.sin(t * 0.3));
                    if (x === 0) ctx.moveTo(x, y);
                    else ctx.lineTo(x, y);
                }
                ctx.stroke();
                t += 0.15;
            } else {
                ctx.beginPath();
                ctx.strokeStyle = 'rgba(255,255,255,0.1)';
                ctx.lineWidth = 1;
                ctx.moveTo(0, h / 2);
                ctx.lineTo(w, h / 2);
                ctx.stroke();
            }

            animFrameRef.current = requestAnimationFrame(draw);
        }

        draw();
        return () => {
            if (animFrameRef.current) cancelAnimationFrame(animFrameRef.current);
        };
    }, [isPlaying, audioMuted, animationPhase]);

    useEffect(() => {
        if (animationPhase === 'cascading' || animationPhase === 'mitigating') {
            setIsPlaying(true);
        } else if (animationPhase === 'complete' || animationPhase === 'idle') {
            const timeout = setTimeout(() => setIsPlaying(false), 2000);
            return () => clearTimeout(timeout);
        }
    }, [animationPhase]);

    // Sync mute state to AudioManager
    useEffect(() => {
        audioManager.setMuted(audioMuted);
    }, [audioMuted]);

    // Sync volume to AudioManager
    useEffect(() => {
        audioManager.setVolume(volume);
    }, [volume]);

    return (
        <motion.div
            className="glass-panel p-4"
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.3, delay: 0.2 }}
            role="region"
            aria-label="Audio Alert Status"
            style={{
                border: glowBorder,
                boxShadow: glowShadow,
                transition: 'border-color 0.4s ease, box-shadow 0.4s ease',
            }}
        >
            <div className="flex items-center justify-between mb-3">
                <h3 className="section-header">
                    Audio Alert
                </h3>
                <div className="flex items-center gap-2">
                    <span className="status-pill"
                        style={{ background: `${statusColor}20`, color: statusColor }}>
                        {status === 'success' ? 'ACTIVE' : status === 'fallback' ? 'FALLBACK' : 'IDLE'}
                    </span>
                    <button
                        onClick={toggleMute}
                        className="ciq-button text-sm px-2 py-0.5 rounded transition-all"
                        style={{ background: 'rgba(255,255,255,0.05)', color: audioMuted ? '#FF5050' : '#00FFAA' }}
                        aria-label="Toggle audio mute"
                    >
                        {audioMuted ? '🔇' : '🔊'}
                    </button>
                </div>
            </div>

            {/* Waveform */}
            <canvas
                ref={canvasRef}
                width={280}
                height={40}
                className="w-full rounded"
                style={{ background: 'rgba(0,0,0,0.3)' }}
                aria-hidden="true"
            />

            {/* Now Playing status */}
            {nowPlaying && (
                <motion.div
                    className="mt-2 text-[10px] font-semibold tracking-wider uppercase"
                    style={{
                        color: animationPhase === 'cascading' ? '#FF5050'
                            : animationPhase === 'complete' ? '#00FFAA'
                                : '#00AAFF',
                    }}
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    transition={{ duration: 0.3 }}
                >
                    {nowPlaying}
                </motion.div>
            )}

            {/* Volume slider */}
            <div className="flex items-center gap-3 mt-3">
                <span
                    className="text-[9px] font-medium uppercase tracking-wider shrink-0"
                    style={{ color: 'rgba(255,255,255,0.4)' }}
                >
                    VOL
                </span>
                <input
                    type="range"
                    min="0"
                    max="1"
                    step="0.05"
                    value={volume}
                    onChange={(e) => setVolume(parseFloat(e.target.value))}
                    className="audio-slider flex-1"
                    aria-label="Adjust audio volume"
                    disabled={audioMuted}
                    style={{ opacity: audioMuted ? 0.3 : 1 }}
                />
                <span
                    className="text-[10px] data-value tabular-nums shrink-0"
                    style={{ color: 'rgba(255,255,255,0.5)', width: 28, textAlign: 'right' }}
                >
                    {Math.round(volume * 100)}
                </span>
            </div>
        </motion.div>
    );
}
