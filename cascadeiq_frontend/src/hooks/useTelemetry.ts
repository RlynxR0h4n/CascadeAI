import { useEffect, useRef } from 'react';
import { useCascadeStore } from '../store/cascadeStore';
import type { TelemetryData } from '../types/models';

const WS_BASE = import.meta.env.VITE_WS_URL || 'ws://localhost:8000';

export function useTelemetry() {
    const wsRef = useRef<WebSocket | null>(null);
    const reconnectTimer = useRef<ReturnType<typeof setTimeout>>(undefined);
    const setTelemetry = useCascadeStore((s) => s.setTelemetry);
    const setWsConnected = useCascadeStore((s) => s.setWsConnected);

    useEffect(() => {
        let unmounted = false;

        function connect() {
            if (unmounted) return;

            const ws = new WebSocket(`${WS_BASE}/ws/telemetry`);
            wsRef.current = ws;

            ws.onopen = () => {
                if (!unmounted) setWsConnected(true);
            };

            ws.onmessage = (event) => {
                try {
                    const data: TelemetryData = JSON.parse(event.data);
                    if (!unmounted) setTelemetry(data);
                } catch {
                    // Ignore malformed messages
                }
            };

            ws.onclose = () => {
                if (!unmounted) {
                    setWsConnected(false);
                    reconnectTimer.current = setTimeout(connect, 3000);
                }
            };

            ws.onerror = () => {
                ws.close();
            };
        }

        connect();

        return () => {
            unmounted = true;
            clearTimeout(reconnectTimer.current);
            if (wsRef.current) {
                wsRef.current.close();
                wsRef.current = null;
            }
        };
    }, [setTelemetry, setWsConnected]);
}
