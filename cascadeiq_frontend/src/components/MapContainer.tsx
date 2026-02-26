import { useMemo, useCallback } from 'react';
import Map, { NavigationControl } from 'react-map-gl/maplibre';
import { DeckGL } from '@deck.gl/react';
import { ScatterplotLayer, ArcLayer, TextLayer } from '@deck.gl/layers';
import { useCascadeStore } from '../store/cascadeStore';
import type { NodeModel, EdgeModel } from '../types/models';
import 'maplibre-gl/dist/maplibre-gl.css';

const NODE_COLORS: Record<string, [number, number, number]> = {
    power: [0, 255, 170],      // Neon green
    water: [0, 150, 255],      // Electric blue
    hospital: [255, 80, 80],   // Warm red
    telecom: [220, 50, 220],   // Magenta
    agri: [180, 220, 80],      // Muted lime
    datacenter: [100, 180, 255], // Steel blue
};

const FAILED_COLOR: [number, number, number] = [255, 50, 50];
const ADVERSARIAL_COLOR: [number, number, number] = [255, 180, 0];
const MITIGATED_COLOR: [number, number, number] = [255, 220, 50];

const INITIAL_VIEW = {
    longitude: 79.5,
    latitude: 16.5,
    zoom: 6.5,
    pitch: 45,
    bearing: -10,
};

export default function MapContainer() {
    const graphSnapshot = useCascadeStore((s) => s.graphSnapshot);
    const failedNodeIds = useCascadeStore((s) => s.failedNodeIds);
    const mitigatedNodeIds = useCascadeStore((s) => s.mitigatedNodeIds);
    const adversarialHighlight = useCascadeStore((s) => s.adversarialHighlight);
    const animationPhase = useCascadeStore((s) => s.animationPhase);
    const selectNode = useCascadeStore((s) => s.selectNode);

    const nodes = graphSnapshot?.nodes || [];
    const edges = graphSnapshot?.edges || [];

    const getNodeColor = useCallback(
        (node: NodeModel): [number, number, number, number] => {
            if (failedNodeIds.has(node.id)) return [...FAILED_COLOR, 230];
            if (adversarialHighlight.has(node.id)) return [...ADVERSARIAL_COLOR, 230];
            if (mitigatedNodeIds.has(node.id)) return [...MITIGATED_COLOR, 200];
            const base = NODE_COLORS[node.type] || [150, 150, 150];
            return [...base, 200];
        },
        [failedNodeIds, mitigatedNodeIds, adversarialHighlight]
    );

    const layers = useMemo(() => {
        if (!nodes.length) return [];

        const nodeMap = new globalThis.Map(nodes.map((n) => [n.id, n]));

        const arcData = edges
            .map((e: EdgeModel) => {
                const s = nodeMap.get(e.source);
                const t = nodeMap.get(e.target);
                if (!s || !t) return null;
                return { ...e, sourceNode: s, targetNode: t };
            })
            .filter(Boolean) as (EdgeModel & { sourceNode: NodeModel; targetNode: NodeModel })[];

        // @ts-ignore — deck.gl v9 layer constructor typing
        const arcLayer = new ArcLayer({
            id: 'arc-layer',
            data: arcData,
            getSourcePosition: (d: any) => [d.sourceNode.longitude, d.sourceNode.latitude],
            getTargetPosition: (d: any) => [d.targetNode.longitude, d.targetNode.latitude],
            getSourceColor: (d: any) => {
                if (failedNodeIds.has(d.source) && failedNodeIds.has(d.target))
                    return [255, 50, 50, 200];
                if (failedNodeIds.has(d.source)) return [255, 100, 50, 160];
                return [0, 255, 170, 60];
            },
            getTargetColor: (d: any) => {
                if (failedNodeIds.has(d.target)) return [255, 50, 50, 200];
                if (failedNodeIds.has(d.source)) return [255, 140, 50, 120];
                return [0, 200, 255, 40];
            },
            getWidth: 1.8,
            greatCircle: false,
            pickable: false,
            updateTriggers: {
                getSourceColor: [failedNodeIds],
                getTargetColor: [failedNodeIds],
            },
        });

        // Halo layer — soft glow behind failed/adversarial nodes
        // @ts-ignore — deck.gl v9 layer constructor typing
        const haloLayer = new ScatterplotLayer({
            id: 'halo-layer',
            data: nodes.filter(
                (n) => failedNodeIds.has(n.id) || adversarialHighlight.has(n.id)
            ),
            getPosition: (d: NodeModel) => [d.longitude, d.latitude],
            getFillColor: (d: NodeModel) => {
                if (failedNodeIds.has(d.id)) return [255, 50, 50, 40];
                return [255, 180, 0, 30];
            },
            getRadius: (d: NodeModel) => Math.max(5000, Math.sqrt(d.capacity) * 700),
            radiusMinPixels: 8,
            radiusMaxPixels: 60,
            pickable: false,
            antialiasing: true,
            stroked: false,
            updateTriggers: {
                data: [failedNodeIds, adversarialHighlight],
                getFillColor: [failedNodeIds, adversarialHighlight],
            },
            // Smooth transitions
            transitions: {
                getRadius: { duration: 600, easing: (t: number) => t * (2 - t) },
                getFillColor: { duration: 400 },
            },
        });

        // @ts-ignore — deck.gl v9 layer constructor typing
        const scatterLayer = new ScatterplotLayer({
            id: 'node-layer',
            data: nodes,
            getPosition: (d: NodeModel) => [d.longitude, d.latitude],
            getFillColor: (d: NodeModel) => getNodeColor(d),
            getRadius: (d: NodeModel) => {
                const base = Math.max(3000, Math.sqrt(d.capacity) * 400);
                if (failedNodeIds.has(d.id)) return base * 1.4;
                if (adversarialHighlight.has(d.id)) return base * 1.3;
                return base;
            },
            radiusMinPixels: 4,
            radiusMaxPixels: 40,
            pickable: true,
            antialiasing: true,
            stroked: true,
            getLineColor: (d: NodeModel) => {
                if (failedNodeIds.has(d.id)) return [255, 50, 50, 255];
                if (adversarialHighlight.has(d.id)) return [255, 180, 0, 255];
                return [255, 255, 255, 60];
            },
            getLineWidth: 1,
            updateTriggers: {
                getFillColor: [failedNodeIds, mitigatedNodeIds, adversarialHighlight],
                getRadius: [failedNodeIds, adversarialHighlight],
                getLineColor: [failedNodeIds, adversarialHighlight],
            },
            // Smooth color + radius transitions
            transitions: {
                getFillColor: { duration: 500, easing: (t: number) => t * (2 - t) },
                getRadius: { duration: 500, easing: (t: number) => t * (2 - t) },
            },
        });

        const majorNodes = nodes.filter(
            (n) => n.type === 'power' && n.capacity > 1500
        );
        // @ts-ignore — deck.gl v9 layer constructor typing
        const textLayer = new TextLayer({
            id: 'text-layer',
            data: majorNodes,
            getPosition: (d: NodeModel) => [d.longitude, d.latitude],
            getText: (d: NodeModel) => d.name.split(' ').slice(0, 2).join(' '),
            getSize: 11,
            getColor: [255, 255, 255, 140],
            getAngle: 0,
            getTextAnchor: 'middle' as const,
            getAlignmentBaseline: 'top' as const,
            getPixelOffset: [0, 18],
            fontFamily: 'Inter, sans-serif',
            fontWeight: 600,
        });

        return [arcLayer, haloLayer, scatterLayer, textLayer];
    }, [nodes, edges, failedNodeIds, mitigatedNodeIds, adversarialHighlight, getNodeColor]);

    return (
        <div className="relative w-full h-full dashboard-map">
            <DeckGL
                initialViewState={INITIAL_VIEW}
                controller={true}
                layers={layers}
                onClick={(info: any) => {
                    if (info?.object) {
                        selectNode(info.object as NodeModel);
                    }
                }}
                getTooltip={({ object }: any) => {
                    if (!object) return null;
                    const n = object as NodeModel;
                    const loadPct = ((n.current_load / n.capacity) * 100).toFixed(1);
                    return {
                        html: `
              <div style="font-family:'Inter',sans-serif;padding:10px 14px;background:rgba(11,15,26,0.95);border:1px solid rgba(0,255,170,0.2);border-radius:10px;color:#fff;min-width:220px;box-shadow:0 8px 32px rgba(0,0,0,0.5);backdrop-filter:blur(12px)">
                <div style="font-weight:700;font-size:13px;margin-bottom:4px;letter-spacing:0.02em">${n.name}</div>
                <div style="font-size:10px;color:rgba(0,255,170,0.6);text-transform:uppercase;letter-spacing:1.5px;margin-bottom:8px;font-weight:600">${n.type}</div>
                <div style="display:grid;grid-template-columns:1fr 1fr;gap:4px;font-size:11px">
                  <span style="color:rgba(255,255,255,0.4)">Capacity</span><span style="font-family:'JetBrains Mono',monospace">${n.capacity} MW</span>
                  <span style="color:rgba(255,255,255,0.4)">Load</span><span style="font-family:'JetBrains Mono',monospace;color:${parseFloat(loadPct) > 80 ? '#FFB400' : '#00FFAA'}">${loadPct}%</span>
                  <span style="color:rgba(255,255,255,0.4)">Population</span><span style="font-family:'JetBrains Mono',monospace">${(n.population_served / 1e6).toFixed(1)}M</span>
                  <span style="color:rgba(255,255,255,0.4)">Status</span><span style="color:${n.status === 'healthy' ? '#00FFAA' : '#FF5050'};font-weight:700">${n.status.toUpperCase()}</span>
                </div>
              </div>
            `,
                    } as any;
                }}
            >
                <Map
                    mapStyle="https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json"
                    style={{ width: '100%', height: '100%' }}
                >
                    <NavigationControl position="bottom-right" />
                </Map>
            </DeckGL>

            {/* Phase indicator overlay */}
            {animationPhase !== 'idle' && animationPhase !== 'complete' && (
                <div
                    className="absolute top-4 left-4 px-4 py-2 rounded-lg text-xs font-bold tracking-widest uppercase glass-panel"
                    style={{
                        background: animationPhase === 'cascading'
                            ? 'rgba(255,50,50,0.15)'
                            : 'rgba(0,255,170,0.15)',
                        color: animationPhase === 'cascading' ? '#FF5050' : '#00FFAA',
                        border: `1px solid ${animationPhase === 'cascading' ? 'rgba(255,50,50,0.3)' : 'rgba(0,255,170,0.3)'}`,
                    }}
                    role="status"
                    aria-live="polite"
                >
                    {animationPhase === 'cascading' ? '⚡ CASCADE IN PROGRESS' : '🛡 MITIGATION ACTIVE'}
                </div>
            )}

            {/* Node count badge */}
            <div
                className="absolute bottom-3 left-3 px-3 py-1.5 rounded-lg text-[10px] data-value glass-panel"
                style={{
                    color: nodes.length > 0 ? '#00FFAA' : '#FF5050',
                }}
                role="status"
                aria-label={`Graph status: ${nodes.length} nodes, ${edges.length} edges`}
            >
                {nodes.length > 0
                    ? `${nodes.length} nodes · ${edges.length} edges`
                    : 'No graph data — check backend'}
            </div>
        </div>
    );
}
