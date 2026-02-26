import { getAudioUrl } from '../api/cascadeApi';

/**
 * CascadeIQ — Cinematic Audio Orchestration Manager
 *
 * Event-driven, abort-safe, fade-controlled audio system.
 * Never auto-plays. All playback must originate from user interaction.
 * All play() calls wrapped in try/catch — no thrown errors, no console noise.
 */
class AudioManager {
    private detectionAudio: HTMLAudioElement | null = null;
    private containmentAudio: HTMLAudioElement | null = null;
    private ambientAudio: HTMLAudioElement | null = null;
    private muted: boolean = false;
    private volume: number = 0.8;
    private ambientBaseVolume: number = 0.1;
    private ambientInitialized: boolean = false;
    private ambientStarted: boolean = false;

    /** Active fade intervals keyed by audio element reference id */
    private fadeIntervals: Map<string, ReturnType<typeof setInterval>> = new Map();
    private nextFadeId: number = 0;

    /** Backward-compat: no-op, audio now loaded on-demand */
    preload(): void {
        // Intentionally empty — audio is created on demand to avoid autoplay issues
    }

    // ============================
    // AMBIENT
    // ============================

    /** Prepare ambient audio element (does NOT play) */
    initializeAmbient(): void {
        if (this.ambientInitialized) return;
        try {
            this.ambientAudio = new Audio(getAudioUrl('static/audio/ambient_loop.mp3'));
            this.ambientAudio.loop = true;
            this.ambientAudio.volume = 0;
            this.ambientAudio.preload = 'auto';
            this.ambientInitialized = true;
        } catch {
            // Graceful — ambient is optional
        }
    }

    /** Start ambient loop with gentle fade-in. Only call after user interaction. */
    startAmbient(): void {
        if (!this.ambientAudio || this.muted || this.ambientStarted) return;
        this.ambientStarted = true;
        this.ambientAudio.volume = 0;
        this.safePlay(this.ambientAudio);
        this.fadeIn(this.ambientAudio, this.ambientBaseVolume * this.volume, 1200);
    }

    /** Duck ambient during voice playback (drop to ~15% of base) */
    duckAmbient(): void {
        if (!this.ambientAudio || this.muted) return;
        this.fadeToVolume(this.ambientAudio, this.ambientBaseVolume * 0.15 * this.volume, 300);
    }

    /** Restore ambient after voice ends */
    restoreAmbient(): void {
        if (!this.ambientAudio || this.muted) return;
        this.fadeToVolume(this.ambientAudio, this.ambientBaseVolume * this.volume, 600);
    }

    // ============================
    // VOICE PLAYBACK
    // ============================

    /** Play detection voice. Stops containment first. Fades in over 400ms. */
    playDetection(path: string): void {
        if (this.muted) return;
        this.stopAudio(this.containmentAudio);
        this.stopAudio(this.detectionAudio);

        try {
            this.detectionAudio = new Audio(path);
            this.detectionAudio.volume = 0;
            this.safePlay(this.detectionAudio);
            this.fadeIn(this.detectionAudio, this.volume, 400);
            this.duckAmbient();

            this.detectionAudio.addEventListener('ended', () => {
                this.restoreAmbient();
            }, { once: true });
        } catch {
            // Graceful fallback
        }
    }

    /** Play containment voice. Stops detection first. Fades in over 400ms. */
    playContainment(path: string): void {
        if (this.muted) return;
        this.stopAudio(this.detectionAudio);
        this.stopAudio(this.containmentAudio);

        try {
            this.containmentAudio = new Audio(path);
            this.containmentAudio.volume = 0;
            this.safePlay(this.containmentAudio);
            this.fadeIn(this.containmentAudio, this.volume, 400);
            this.duckAmbient();

            this.containmentAudio.addEventListener('ended', () => {
                this.restoreAmbient();
            }, { once: true });
        } catch {
            // Graceful fallback
        }
    }

    // ============================
    // FADE ENGINE
    // ============================

    /**
     * Fade audio volume from current level to targetVolume over duration ms.
     * Uses 16ms steps (~60fps). Stores interval for cleanup.
     */
    private fadeIn(audio: HTMLAudioElement, targetVolume: number, duration: number): void {
        this.clearFade(audio);
        const clamped = Math.max(0, Math.min(1, targetVolume));
        const steps = Math.max(1, Math.floor(duration / 16));
        const increment = clamped / steps;
        let current = 0;
        let step = 0;

        const fadeId = `fade_${this.nextFadeId++}`;
        const interval = setInterval(() => {
            step++;
            current += increment;
            if (step >= steps) {
                audio.volume = clamped;
                this.clearFadeById(fadeId);
                return;
            }
            audio.volume = Math.min(clamped, current);
        }, 16);

        this.fadeIntervals.set(fadeId, interval);
        this.setAudioFadeId(audio, fadeId);
    }

    /**
     * Fade audio volume from current level to 0 over duration ms, then pause.
     */
    private fadeOut(audio: HTMLAudioElement, duration: number): void {
        this.clearFade(audio);
        const startVolume = audio.volume;
        if (startVolume <= 0) {
            this.pauseAndReset(audio);
            return;
        }
        const steps = Math.max(1, Math.floor(duration / 16));
        const decrement = startVolume / steps;
        let current = startVolume;
        let step = 0;

        const fadeId = `fade_${this.nextFadeId++}`;
        const interval = setInterval(() => {
            step++;
            current -= decrement;
            if (step >= steps || current <= 0) {
                audio.volume = 0;
                this.pauseAndReset(audio);
                this.clearFadeById(fadeId);
                return;
            }
            audio.volume = Math.max(0, current);
        }, 16);

        this.fadeIntervals.set(fadeId, interval);
        this.setAudioFadeId(audio, fadeId);
    }

    /** Fade to an arbitrary target volume (used for ambient ducking/restore) */
    private fadeToVolume(audio: HTMLAudioElement, targetVolume: number, duration: number): void {
        this.clearFade(audio);
        const clamped = Math.max(0, Math.min(1, targetVolume));
        const startVolume = audio.volume;
        const diff = clamped - startVolume;
        if (Math.abs(diff) < 0.001) {
            audio.volume = clamped;
            return;
        }
        const steps = Math.max(1, Math.floor(duration / 16));
        const increment = diff / steps;
        let current = startVolume;
        let step = 0;

        const fadeId = `fade_${this.nextFadeId++}`;
        const interval = setInterval(() => {
            step++;
            current += increment;
            if (step >= steps) {
                audio.volume = clamped;
                this.clearFadeById(fadeId);
                return;
            }
            audio.volume = Math.max(0, Math.min(1, current));
        }, 16);

        this.fadeIntervals.set(fadeId, interval);
        this.setAudioFadeId(audio, fadeId);
    }

    // ============================
    // FADE TRACKING
    // ============================

    /** WeakMap to track which fadeId is active for an audio element */
    private audioFadeMap = new WeakMap<HTMLAudioElement, string>();

    private setAudioFadeId(audio: HTMLAudioElement, fadeId: string): void {
        const prevId = this.audioFadeMap.get(audio);
        if (prevId) this.clearFadeById(prevId);
        this.audioFadeMap.set(audio, fadeId);
    }

    private clearFade(audio: HTMLAudioElement): void {
        const fadeId = this.audioFadeMap.get(audio);
        if (fadeId) {
            this.clearFadeById(fadeId);
            this.audioFadeMap.delete(audio);
        }
    }

    private clearFadeById(fadeId: string): void {
        const interval = this.fadeIntervals.get(fadeId);
        if (interval) {
            clearInterval(interval);
            this.fadeIntervals.delete(fadeId);
        }
    }

    // ============================
    // CONTROLS
    // ============================

    /** Stop and clean up a single audio element */
    private stopAudio(audio: HTMLAudioElement | null): void {
        if (!audio) return;
        this.clearFade(audio);
        try {
            audio.pause();
            audio.currentTime = 0;
        } catch {
            // Element may already be disposed
        }
    }

    private pauseAndReset(audio: HTMLAudioElement): void {
        try {
            audio.pause();
            audio.currentTime = 0;
        } catch {
            // Graceful
        }
    }

    private safePlay(audio: HTMLAudioElement): void {
        try {
            const playPromise = audio.play();
            if (playPromise) {
                playPromise.catch(() => {
                    // Browser autoplay policy — swallow silently
                });
            }
        } catch {
            // Graceful
        }
    }

    /** Mute/unmute. Mute pauses all. Unmute resumes ambient only. */
    setMuted(value: boolean): void {
        this.muted = value;
        if (value) {
            this.stopAudio(this.detectionAudio);
            this.stopAudio(this.containmentAudio);
            if (this.ambientAudio) {
                this.clearFade(this.ambientAudio);
                try { this.ambientAudio.pause(); } catch { /* */ }
            }
        } else {
            if (this.ambientAudio && this.ambientStarted) {
                this.safePlay(this.ambientAudio);
                this.fadeToVolume(this.ambientAudio, this.ambientBaseVolume * this.volume, 600);
            }
        }
    }

    /** Set master volume (0–1). Applies to all active audio immediately. */
    setVolume(level: number): void {
        this.volume = Math.max(0, Math.min(1, level));
        if (this.detectionAudio && !this.detectionAudio.paused) {
            this.detectionAudio.volume = this.volume;
        }
        if (this.containmentAudio && !this.containmentAudio.paused) {
            this.containmentAudio.volume = this.volume;
        }
        if (this.ambientAudio && !this.ambientAudio.paused) {
            this.ambientAudio.volume = this.ambientBaseVolume * this.volume;
        }
    }

    /** Stop all audio, fade out, clear everything. */
    stopAll(): void {
        if (this.detectionAudio) {
            this.fadeOut(this.detectionAudio, 200);
            this.detectionAudio = null;
        }
        if (this.containmentAudio) {
            this.fadeOut(this.containmentAudio, 200);
            this.containmentAudio = null;
        }

        if (this.ambientAudio) {
            try {
                this.ambientAudio.pause();
                this.ambientAudio.currentTime = 0;
            } catch { /* */ }
        }
        this.ambientStarted = false;
    }

    /** Hard abort — immediate cleanup, no fades. Safe from any state. */
    abort(): void {
        this.fadeIntervals.forEach((interval) => clearInterval(interval));
        this.fadeIntervals.clear();

        if (this.detectionAudio) {
            try { this.detectionAudio.pause(); } catch { /* */ }
            this.detectionAudio = null;
        }
        if (this.containmentAudio) {
            try { this.containmentAudio.pause(); } catch { /* */ }
            this.containmentAudio = null;
        }
        if (this.ambientAudio) {
            try { this.ambientAudio.pause(); this.ambientAudio.currentTime = 0; } catch { /* */ }
        }
        this.ambientStarted = false;
    }

    /** Expose current volume for store sync */
    getVolume(): number {
        return this.volume;
    }

    /** Expose muted state */
    isMuted(): boolean {
        return this.muted;
    }
}

export const audioManager = new AudioManager();
