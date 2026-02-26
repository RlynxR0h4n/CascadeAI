import { useEffect, useState, useMemo } from 'react';
import { motion, AnimatePresence } from 'framer-motion';

interface Props {
    onComplete: () => void;
}

/** Generate deterministic particle positions for the background */
function useParticles(count: number) {
    return useMemo(
        () =>
            Array.from({ length: count }, (_, i) => ({
                id: i,
                left: `${(i * 37 + 13) % 100}%`,
                duration: `${6 + (i % 5) * 2}s`,
                delay: `${(i * 0.7) % 4}s`,
                size: 1.5 + (i % 3),
            })),
        [count]
    );
}

export default function LandingScreen({ onComplete }: Props) {
    const [phase, setPhase] = useState(0);
    const particles = useParticles(20);

    useEffect(() => {
        const t1 = setTimeout(() => setPhase(1), 600);
        const t2 = setTimeout(() => setPhase(2), 1400);
        const t3 = setTimeout(() => setPhase(3), 2400);
        const t4 = setTimeout(onComplete, 4200);
        return () => {
            clearTimeout(t1);
            clearTimeout(t2);
            clearTimeout(t3);
            clearTimeout(t4);
        };
    }, [onComplete]);

    return (
        <AnimatePresence>
            <motion.div
                className="fixed inset-0 z-[100] flex flex-col items-center justify-center overflow-hidden"
                style={{ background: '#0B0F1A' }}
                initial={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                transition={{ duration: 0.8 }}
            >
                {/* Slow-zoom grid background */}
                <motion.div
                    className="absolute inset-0 opacity-10"
                    animate={{ scale: [1, 1.08, 1] }}
                    transition={{ duration: 12, repeat: Infinity, ease: 'easeInOut' }}
                >
                    <svg width="100%" height="100%">
                        <defs>
                            <pattern
                                id="landing-grid"
                                width="60"
                                height="60"
                                patternUnits="userSpaceOnUse"
                            >
                                <path
                                    d="M 60 0 L 0 0 0 60"
                                    fill="none"
                                    stroke="rgba(0,255,170,0.3)"
                                    strokeWidth="0.5"
                                />
                            </pattern>
                        </defs>
                        <rect width="100%" height="100%" fill="url(#landing-grid)" />
                    </svg>
                </motion.div>

                {/* Floating particles */}
                {particles.map((p) => (
                    <div
                        key={p.id}
                        className="particle"
                        style={{
                            left: p.left,
                            bottom: '-4px',
                            width: `${p.size}px`,
                            height: `${p.size}px`,
                            '--particle-duration': p.duration,
                            '--particle-delay': p.delay,
                        } as React.CSSProperties}
                    />
                ))}

                {/* Radial glow pulse */}
                <motion.div
                    className="absolute w-[600px] h-[600px] rounded-full"
                    style={{
                        background:
                            'radial-gradient(circle, rgba(0,255,170,0.06) 0%, rgba(0,170,255,0.03) 40%, transparent 70%)',
                    }}
                    animate={{ scale: [1, 1.3, 1], opacity: [0.3, 0.6, 0.3] }}
                    transition={{ duration: 3, repeat: Infinity, ease: 'easeInOut' }}
                />

                {/* Radar sweep ring */}
                <motion.div
                    className="absolute w-[300px] h-[300px]"
                    style={{ opacity: phase >= 3 ? 0.4 : 0 }}
                    initial={{ opacity: 0 }}
                    animate={phase >= 3 ? { opacity: 0.4 } : {}}
                    transition={{ duration: 0.5 }}
                >
                    <svg viewBox="0 0 300 300" className="w-full h-full">
                        <circle
                            cx="150"
                            cy="150"
                            r="140"
                            fill="none"
                            stroke="rgba(0,255,170,0.1)"
                            strokeWidth="1"
                        />
                        <circle
                            cx="150"
                            cy="150"
                            r="100"
                            fill="none"
                            stroke="rgba(0,255,170,0.06)"
                            strokeWidth="0.5"
                        />
                        <circle
                            cx="150"
                            cy="150"
                            r="60"
                            fill="none"
                            stroke="rgba(0,255,170,0.04)"
                            strokeWidth="0.5"
                        />
                        <motion.line
                            x1="150"
                            y1="150"
                            x2="150"
                            y2="10"
                            stroke="url(#radar-grad)"
                            strokeWidth="2"
                            animate={{ rotate: 360 }}
                            transition={{
                                duration: 3,
                                repeat: Infinity,
                                ease: 'linear',
                            }}
                            style={{ transformOrigin: '150px 150px' }}
                        />
                        <defs>
                            <linearGradient id="radar-grad" x1="0" y1="1" x2="0" y2="0">
                                <stop offset="0%" stopColor="rgba(0,255,170,0)" />
                                <stop offset="100%" stopColor="rgba(0,255,170,0.6)" />
                            </linearGradient>
                        </defs>
                    </svg>
                </motion.div>

                {/* Title — staggered character entrance */}
                <motion.h1
                    className="relative text-6xl font-black tracking-[0.3em] text-transparent bg-clip-text"
                    style={{
                        backgroundImage:
                            'linear-gradient(135deg, #00FFAA 0%, #00AAFF 50%, #AA00FF 100%)',
                    }}
                    initial={{ opacity: 0, y: 30, filter: 'blur(8px)' }}
                    animate={phase >= 0 ? { opacity: 1, y: 0, filter: 'blur(0px)' } : {}}
                    transition={{ duration: 0.8, ease: 'easeOut' }}
                >
                    CASCADEIQ
                </motion.h1>

                {/* Subtitle */}
                <motion.p
                    className="relative mt-4 text-sm font-semibold tracking-[0.2em] uppercase"
                    style={{ color: '#4AE3B5' }}
                    initial={{ opacity: 0, y: 10 }}
                    animate={phase >= 1 ? { opacity: 1, y: 0 } : {}}
                    transition={{ duration: 0.6, delay: 0.1 }}
                >
                    Autonomous Infrastructure Defense Oracle
                </motion.p>

                {/* Tagline */}
                <motion.p
                    className="relative mt-8 max-w-2xl text-center text-base italic"
                    style={{ color: 'rgba(255,255,255,0.4)' }}
                    initial={{ opacity: 0 }}
                    animate={phase >= 2 ? { opacity: 1 } : {}}
                    transition={{ duration: 0.8 }}
                >
                    "By the time a human reads the alert, the cascade has already been
                    stopped."
                </motion.p>

                {/* Version badge */}
                <motion.div
                    className="relative mt-6 px-3 py-1 rounded-full text-[10px] font-mono tracking-wider"
                    style={{
                        background: 'rgba(0,255,170,0.08)',
                        border: '1px solid rgba(0,255,170,0.15)',
                        color: 'rgba(0,255,170,0.6)',
                    }}
                    initial={{ opacity: 0 }}
                    animate={phase >= 2 ? { opacity: 1 } : {}}
                    transition={{ duration: 0.4, delay: 0.3 }}
                >
                    v2.1 · ANDHRA PRADESH · 50 NODES
                </motion.div>

                {/* Loading bar — radar sweep style */}
                <motion.div
                    className="relative mt-10 h-[2px] rounded-full overflow-hidden"
                    style={{ width: 240, background: 'rgba(255,255,255,0.06)' }}
                    initial={{ opacity: 0 }}
                    animate={phase >= 3 ? { opacity: 1 } : {}}
                >
                    <motion.div
                        className="h-full rounded-full"
                        style={{
                            background:
                                'linear-gradient(90deg, transparent, #00FFAA 40%, #00AAFF 80%, transparent)',
                        }}
                        initial={{ width: '0%' }}
                        animate={phase >= 3 ? { width: '100%' } : {}}
                        transition={{ duration: 1.5, ease: 'easeInOut' }}
                    />
                </motion.div>

                {/* Loading text */}
                <motion.p
                    className="relative mt-3 text-[10px] font-mono tracking-[0.15em] uppercase"
                    style={{ color: 'rgba(255,255,255,0.2)' }}
                    initial={{ opacity: 0 }}
                    animate={phase >= 3 ? { opacity: 1 } : {}}
                    transition={{ duration: 0.4 }}
                >
                    Initializing defense systems...
                </motion.p>
            </motion.div>
        </AnimatePresence>
    );
}
