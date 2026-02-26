import { useCascadeStore } from '../store/cascadeStore';
import { useEffect, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';

export default function ToastOverlay() {
    const error = useCascadeStore((s) => s.errorMessage);
    const setError = useCascadeStore((s) => s.setError);
    const [visible, setVisible] = useState(false);

    useEffect(() => {
        if (error) {
            setVisible(true);
            const t = setTimeout(() => {
                setVisible(false);
                setTimeout(() => setError(null), 300);
            }, 5000);
            return () => clearTimeout(t);
        }
    }, [error, setError]);

    return (
        <AnimatePresence>
            {visible && error && (
                <motion.div
                    className="fixed top-4 right-4 z-50 px-5 py-3 shadow-2xl max-w-md glass-panel glow-border-red"
                    style={{ color: '#FF8080' }}
                    role="alert"
                    initial={{ opacity: 0, y: -20, x: 20 }}
                    animate={{ opacity: 1, y: 0, x: 0 }}
                    exit={{ opacity: 0, y: -20 }}
                    transition={{ duration: 0.3 }}
                >
                    <div className="flex items-start gap-3">
                        <span className="text-sm">⚠️</span>
                        <div className="flex-1">
                            <p className="text-xs font-semibold mb-0.5" style={{ color: '#FF5050' }}>Error</p>
                            <p className="text-[11px]" style={{ color: 'rgba(255,128,128,0.8)' }}>{error}</p>
                        </div>
                        <button onClick={() => { setVisible(false); setError(null); }} className="text-xs opacity-50 hover:opacity-100" aria-label="Dismiss error">✕</button>
                    </div>
                </motion.div>
            )}
        </AnimatePresence>
    );
}
