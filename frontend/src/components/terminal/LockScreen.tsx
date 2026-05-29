import { useEffect, useRef, useState } from 'react';

type LockScreenProps = {
    onUnlock: () => void;
};

const LOCK_PASSWORD = '1975';

function LockScreen({ onUnlock }: LockScreenProps) {
    const [inputValue, setInputValue] = useState('');
    const [status, setStatus] = useState<'idle' | 'error' | 'granted'>('idle');
    const [step, setStep] = useState(0);
    const inputRef = useRef<HTMLInputElement>(null);

    useEffect(() => {
        const timers = [
            setTimeout(() => setStep(s => Math.max(s, 1)), 200),
            setTimeout(() => setStep(s => Math.max(s, 2)), 700),
            setTimeout(() => setStep(s => Math.max(s, 3)), 1200),
            setTimeout(() => setStep(s => Math.max(s, 4)), 1700),
        ];
        return () => timers.forEach(clearTimeout);
    }, []);

    useEffect(() => {
        const t = setTimeout(() => inputRef.current?.focus(), 1900);
        return () => clearTimeout(t);
    }, []);

    const cls = (minStep: number) =>
        step >= minStep ? 'opacity-100 animate-fade-in-echo' : 'opacity-0 pointer-events-none';

    const handleSubmit = () => {
        if (status === 'granted') return;
        if (inputValue === LOCK_PASSWORD) {
            setStatus('granted');
            setTimeout(onUnlock, 1200);
        } else {
            setStatus('error');
            setInputValue('');
            setTimeout(() => setStatus('idle'), 1600);
        }
    };

    return (
        <div
            className="fixed inset-0 z-[75] flex items-center justify-center select-none"
            style={{ background: 'radial-gradient(circle at 10% 20%, #0a1907 0%, #030d02 45%, #020702 100%)' }}
            onClick={() => inputRef.current?.focus()}
        >
            {/* Scanlines */}
            <div
                aria-hidden="true"
                className="pointer-events-none absolute inset-0 animate-scanlines opacity-80 bg-[repeating-linear-gradient(0deg,transparent,transparent_2px,rgba(0,255,0,0.04)_2px,rgba(0,255,0,0.04)_4px)]"
            />
            {/* Vignette */}
            <div
                aria-hidden="true"
                className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_center,transparent_40%,rgba(0,0,0,0.75)_100%)]"
            />

            <div className="relative z-10 flex w-full max-w-[580px] flex-col items-center px-6 text-center">

                {/* Boot lines */}
                <div className="mb-5 w-full text-left font-terminal text-[11px] leading-relaxed text-[#1a7a00]">
                    <p className={cls(1)}>
                        &gt; SOLICITUDES ALCANZADAS:{' '}
                        <span className="text-[#ff6f6f] [text-shadow:0_0_8px_#ff3939]">5 / 5</span>
                    </p>
                    <p className={cls(2)}>
                        &gt; ESTADO DEL SISTEMA:{' '}
                        <span className="animate-pulse font-bold text-[#ff6f6f] [text-shadow:0_0_8px_#ff3939]">
                            BLOQUEADO ✗
                        </span>
                    </p>
                    <p className={cls(3)}>
                        &gt; SE REQUIERE CODIGO DE ACCESO PARA CONTINUAR
                        <span className="animate-blink">_</span>
                    </p>
                </div>

                {/* Separator */}
                <p className={`${cls(3)} mb-5 w-full text-[11px] text-[#1a7a00]`}>
                    ════════════════════════════════════════════
                </p>

                {/* Main title */}
                <div className={cls(3)}>
                    <p
                        className="font-terminal-display leading-none text-[#ff6f6f] [text-shadow:0_0_20px_#ff3939,0_0_50px_#ff3939] animate-flicker"
                        style={{ fontSize: 'clamp(3rem, 14vw, 5.5rem)' }}
                    >
                        SISTEMA
                    </p>
                    <p
                        className="font-terminal-display leading-none text-[#ff6f6f] [text-shadow:0_0_20px_#ff3939,0_0_50px_#ff3939] animate-flicker"
                        style={{ fontSize: 'clamp(3rem, 14vw, 5.5rem)' }}
                    >
                        BLOQUEADO
                    </p>
                </div>

                {/* Password input area */}
                <div className={`${cls(4)} mt-7 w-full`}>
                    <p className="mb-3 font-terminal text-[11px] tracking-[3px] text-[#1a7a00]">
                        // INGRESA TU CODIGO DE ACCESO //
                    </p>

                    <div
                        className={`relative flex items-center gap-3 border px-4 py-3 transition-colors cursor-text ${
                            status === 'error'
                                ? 'border-[#ff3939] bg-[rgba(48,9,9,0.6)]'
                                : status === 'granted'
                                ? 'border-[#39ff14] bg-[rgba(0,30,0,0.5)]'
                                : 'border-[#1a7a00] bg-[rgba(0,15,0,0.4)] hover:border-[#39ff14]'
                        }`}
                    >
                        <span className="shrink-0 font-terminal text-[12px] text-[#1a7a00]">&gt;</span>
                        <span className={`flex-1 font-terminal text-[18px] tracking-[10px] ${
                            status === 'granted'
                                ? 'text-[#39ff14] [text-shadow:0_0_8px_#39ff14]'
                                : 'text-[#80ff60] [text-shadow:0_0_6px_#39ff14]'
                        }`}>
                            {'●'.repeat(inputValue.length)}
                            {status !== 'granted' && (
                                <span className="animate-blink tracking-normal">_</span>
                            )}
                        </span>
                        <input
                            ref={inputRef}
                            type="password"
                            inputMode="numeric"
                            className="absolute inset-0 w-full h-full opacity-0 cursor-text"
                            value={inputValue}
                            onChange={(e) => {
                                if (status === 'granted') return;
                                if (status === 'error') return;
                                setInputValue(e.target.value.slice(0, 10));
                            }}
                            onKeyDown={(e) => e.key === 'Enter' && handleSubmit()}
                            autoComplete="off"
                            autoCorrect="off"
                            spellCheck={false}
                        />
                    </div>

                    {/* Status line */}
                    <div className="mt-2 h-4 font-terminal text-[11px]">
                        {status === 'error' && (
                            <p className="animate-fade-in-echo text-[#ff6f6f] [text-shadow:0_0_6px_#ff3939]">
                                &gt; CODIGO INCORRECTO — ACCESO DENEGADO ✗
                            </p>
                        )}
                        {status === 'granted' && (
                            <p className="animate-fade-in-echo animate-pulse text-[#39ff14] [text-shadow:0_0_8px_#39ff14]">
                                &gt; ACCESO CONCEDIDO ✓ — INICIANDO PROTOCOLO...
                            </p>
                        )}
                    </div>

                    <button
                        type="button"
                        onClick={handleSubmit}
                        className="mt-5 touch-manipulation border border-[#1a7a00] bg-transparent px-8 py-2 font-terminal text-[11px] tracking-[4px] text-[#1a7a00] transition hover:border-[#39ff14] hover:text-[#39ff14] hover:[text-shadow:0_0_8px_#39ff14] active:scale-95 focus:outline-none"
                    >
                        [ CONFIRMAR ACCESO ]
                    </button>
                </div>

                {/* Bottom separator */}
                <p className={`${cls(4)} mt-7 w-full text-[11px] text-[#1a7a00]`}>
                    ════════════════════════════════════════════
                </p>
            </div>
        </div>
    );
}

export default LockScreen;
