import { useEffect, useState } from 'react';

type BirthdayLandingProps = {
    onClose: () => void;
};

const TODAY = new Date().toLocaleDateString('es-ES', {
    weekday: 'long', day: '2-digit', month: 'long', year: 'numeric',
}).toUpperCase();

function BirthdayLanding({ onClose }: BirthdayLandingProps) {
    const [step, setStep] = useState(0);

    useEffect(() => {
        const timers = [
            setTimeout(() => setStep(s => Math.max(s, 1)), 200),
            setTimeout(() => setStep(s => Math.max(s, 2)), 700),
            setTimeout(() => setStep(s => Math.max(s, 3)), 1200),
            setTimeout(() => setStep(s => Math.max(s, 4)), 1700),
            setTimeout(() => setStep(s => Math.max(s, 5)), 2300),
            setTimeout(() => setStep(s => Math.max(s, 6)), 3100),
            setTimeout(() => setStep(s => Math.max(s, 7)), 4000),
        ];
        return () => timers.forEach(clearTimeout);
    }, []);

    const cls = (minStep: number) =>
        step >= minStep
            ? 'opacity-100 animate-fade-in-echo'
            : 'opacity-0 pointer-events-none';

    return (
        <div
            onClick={onClose}
            className="fixed inset-0 z-[80] flex items-center justify-center cursor-default select-none"
            style={{
                background:
                    'radial-gradient(circle at 10% 20%, #0a1907 0%, #030d02 45%, #020702 100%)',
            }}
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

            {/* Content */}
            <div className="relative z-10 flex w-full max-w-[620px] flex-col items-center px-6 text-center">

                {/* Boot lines */}
                <div className="mb-5 w-full text-left font-terminal text-[11px] leading-relaxed text-[#1a7a00]">
                    <p className={cls(1)}>&gt; INICIANDO PROTOCOLO ESPECIAL<span className="animate-blink">_</span></p>
                    <p className={cls(2)}>&gt; IDENTIFICACION: <span className="text-[#39ff14]">ROCKSTAR</span></p>
                    <p className={cls(3)}>&gt; FECHA DEL SISTEMA: <span className="text-[#39ff14]">{TODAY}</span></p>
                    <p className={cls(4)}>
                        &gt; ACCESO:{' '}
                        <span className="animate-pulse font-bold text-[#39ff14] [text-shadow:0_0_8px_#39ff14]">
                            CONCEDIDO ✓
                        </span>
                    </p>
                </div>

                {/* Separator */}
                <p className={`${cls(4)} mb-5 w-full text-[11px] text-[#1a7a00]`}>
                    ════════════════════════════════════════════
                </p>

                {/* Main message */}
                <div className={cls(5)}>
                    <p className="mb-1 font-terminal text-[11px] tracking-[4px] text-[#1a7a00]">
                        // MENSAJE DEL SISTEMA //
                    </p>

                    <p className="font-terminal-display leading-none text-[#80ff60] [text-shadow:0_0_20px_#39ff14,0_0_50px_#39ff14,0_0_90px_#1a7a00] animate-flicker"
                        style={{ fontSize: 'clamp(3.5rem, 15vw, 6rem)' }}>
                        ROCKSTAR
                    </p>

                    <p className="mt-1 font-terminal-display tracking-[3px] text-[#39ff14] [text-shadow:0_0_12px_#39ff14]"
                        style={{ fontSize: 'clamp(1.4rem, 5vw, 2.2rem)' }}>
                        OYE, HOY ES TU CUMPLEAÑOS
                    </p>

                    <p className="font-terminal-display tracking-[4px] text-[#80ff60] [text-shadow:0_0_18px_#39ff14]"
                        style={{ fontSize: 'clamp(1.2rem, 4vw, 1.8rem)' }}>
                        TIENES EL CONTROL
                    </p>

                    <p className="mt-1 font-terminal-display tracking-[2px] text-[#1a7a00]"
                        style={{ fontSize: 'clamp(1rem, 3vw, 1.4rem)' }}>
                        LA NOCHE ES TUYA 🎸
                    </p>
                </div>

                {/* Separator */}
                <p className={`${cls(6)} mt-5 w-full text-[11px] text-[#1a7a00]`}>
                    ════════════════════════════════════════════
                </p>

                {/* Footer hint */}
                <p className={`${cls(7)} mt-4 animate-blink font-terminal text-[11px] tracking-[3px] text-[#1a7a00]`}>
                    [ TOCA CUALQUIER LUGAR PARA CONTINUAR ]
                </p>
            </div>
        </div>
    );
}

export default BirthdayLanding;
