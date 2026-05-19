import { useEffect, useState } from 'react';

type TerminalHeaderProps = {
    totalSongs: number;
    detectedLibraryPath: string;
    isOffline?: boolean;
    onStatusClick?: () => void;
};

const BORDER_LINE = '################################################################################';

function TerminalHeader({ totalSongs, detectedLibraryPath, isOffline = false, onStatusClick }: TerminalHeaderProps) {
    const [ping, setPing] = useState(12);
    const [netBytes, setNetBytes] = useState(4092);

    useEffect(() => {
        // Simulador místico de red (avanza muy rápido)
        const netTimer = setInterval(() => {
            if (!isOffline) {
                setPing(Math.floor(Math.random() * 8) + 8); // Entre 8 y 15ms
                
                // Salto aleatorio de bytes procesados
                if (Math.random() > 0.4) {
                    setNetBytes(prev => prev + Math.floor(Math.random() * 256));
                }
            }
        }, 800);

        return () => {
            clearInterval(netTimer);
        };
    }, [isOffline]);

    const shortPath = (() => {
        if (!detectedLibraryPath) return '';
        const parts = detectedLibraryPath.split(/[/\\]/).filter(Boolean);
        if (parts.length <= 2) return detectedLibraryPath;
        return `...\\${parts.slice(-2).join('\\')}`;
    })();

    return (
        <header className="mb-2 border border-[#1a7a00] bg-[rgba(0,30,0,0.4)] p-2">
            <p className="mb-1 overflow-hidden whitespace-nowrap text-[11px] text-[#1a7a00]">{BORDER_LINE}</p>
            <div className="flex justify-between items-center mr-5">
                <h1 className="animate-flicker font-terminal-display text-[1.2rem] tracking-[0.13em] text-[#80ff60] [text-shadow:0_0_20px_#39ff14,0_0_40px_#1a7a00]">
                    # ROCK_DATABASE ▶
                </h1>
                <p className="text-[11px]">
                    # STATUS:{' '}
                    {isOffline ? (
                        <span className="animate-pulse font-bold tracking-[2px] text-[#ff3939] [text-shadow:0_0_8px_#ff3939]">
                            OFFLINE
                        </span>
                    ) : (
                        <span onClick={onStatusClick} className="animate-pulse font-bold tracking-[2px] text-[#39ff14] [text-shadow:0_0_8px_#39ff14]">
                            ONLINE
                        </span>
                    )}
                </p>
            </div>
            <p className="text-[12px] leading-relaxed text-[#1a7a00]">
                # HOST: rock-terminal.local # ARCH: x86_64
                <br />
                # NET I/O: <span className="text-[#39ff14] w-[70px] inline-block">{netBytes}Kb</span> # PING: <span className="text-[#39ff14] w-[40px] inline-block">{isOffline ? 'ERR' : `${ping}ms`}</span>
                <br />
                # LIBRARY: <span className="break-all text-[#39ff14]">{shortPath}</span> # SONGS: <span className="text-[#39ff14]">{totalSongs}</span>
                <br />
                # SYSTEM:{' '}
                <span className="text-[#39ff14]">ACTIVE</span> <span className="animate-blink">_</span>
            </p>
            <p className="mt-1 overflow-hidden whitespace-nowrap text-[11px] text-[#1a7a00]">{BORDER_LINE}</p>
        </header>
    );
}

export default TerminalHeader;
