import { useEffect, useState } from 'react';

// Genera una barra visual estilo terminal: [█████░░░░░]
const generateBar = (percent: number, length = 10) => {
    const filledCount = Math.round((percent / 100) * length);
    return '[' + '█'.repeat(filledCount) + '░'.repeat(length - filledCount) + ']';
};

function StatusBar() {
    const [memory, setMemory] = useState('62.4');
    const [cpuPercent, setCpuPercent] = useState(12);

    useEffect(() => {
        const interval = setInterval(() => {
            // Fluctuación de memoria
            const randomMem = (112 + Math.random() * 6).toFixed(1);
            setMemory(randomMem);

            // Fluctuación de CPU (a veces pequeños picos)
            const isSpike = Math.random() > 0.8;
            const newCpu = isSpike 
                ? Math.floor(Math.random() * 40) + 20  // Pico entre 20% y 60%
                : Math.floor(Math.random() * 15) + 2;   // Normal entre 2% y 17%
            setCpuPercent(newCpu);

        }, 1100);

        return () => clearInterval(interval);
    }, []);

    // 62.4GB de 128GB es aprox 48%
    const memPercent = Math.round((parseFloat(memory) / 128) * 100);

    return (
        <footer className="flex mt-2 justify-between items-center text-[11px] sm:text-[12px] text-[#1a7a00] font-terminal-display tracking-widest border-t border-[#1a7a00]/30 pt-1">
            <span className="hidden sm:inline-block">ROCK_DB © 2026 | ALL RIGHTS RESERVED</span>
            <span className="sm:hidden">ROCK_DB SYS</span>
            <div className="flex gap-4">
                <span>
                    CPU: {generateBar(cpuPercent, 8)} <span className="inline-block w-[3ch] text-right">{cpuPercent}%</span>
                </span>
                <span>
                    MEM: {generateBar(memPercent, 8)} <span className="inline-block w-[6ch] text-right">{memory}G</span>
                </span>
            </div>
        </footer>
    );
}

export default StatusBar;
