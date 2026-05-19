import React, { useEffect, useRef, useState } from 'react';

type VirtualKeyboardProps = {
    isVisible: boolean;
    onQueryChange: (query: string | ((prev: string) => string)) => void;
    onClose: () => void;
};

const LAYOUT_LETTERS = [
    ['q', 'w', 'e', 'r', 't', 'y', 'u', 'i', 'o', 'p'],
    ['a', 's', 'd', 'f', 'g', 'h', 'j', 'k', 'l', 'ñ'],
    ['SHIFT', 'z', 'x', 'c', 'v', 'b', 'n', 'm', 'BACKSPACE']
];

const LAYOUT_NUMBERS = [
    ['1', '2', '3', '4', '5', '6', '7', '8', '9', '0'],
    ['-', '/', ':', ';', '(', ')', '$', '&', '@', '"'],
    ['#+=', '.', ',', '?', '!', '\'', '_', 'BACKSPACE']
];

function VirtualKeyboard({ isVisible, onQueryChange, onClose }: VirtualKeyboardProps) {
    const keyboardRef = useRef<HTMLDivElement>(null);
    const [isNumeric, setIsNumeric] = useState(false);
    const [isUpper, setIsUpper] = useState(true);

    useEffect(() => {
        if (!isVisible) return;

        const handleClickOutside = (e: MouseEvent | TouchEvent) => {
            const target = e.target as HTMLElement | null;
            if (
                target &&
                keyboardRef.current &&
                !keyboardRef.current.contains(target) &&
                target.id !== 'searchInput'
            ) {
                onClose();
            }
        };

        document.addEventListener('mousedown', handleClickOutside);
        document.addEventListener('touchstart', handleClickOutside);

        return () => {
            document.removeEventListener('mousedown', handleClickOutside);
            document.removeEventListener('touchstart', handleClickOutside);
        };
    }, [isVisible, onClose]);

    if (!isVisible) return null;

    const handleKeyPress = (e: React.PointerEvent, key: string) => {
        e.preventDefault();
        
        switch (key) {
            case 'BACKSPACE':
                onQueryChange(prev => prev.slice(0, -1));
                break;
            case 'SPACE':
                onQueryChange(prev => prev + ' ');
                break;
            case 'ENTER':
                document.getElementById('searchInput')?.blur();
                onClose();
                break;
            case 'SHIFT':
                setIsUpper(!isUpper);
                break;
            case '123':
            case 'ABC':
                setIsNumeric(!isNumeric);
                break;
            case '#+=':
                // could add symbol layout here, just reuse numbers for now
                break;
            default:
                onQueryChange(prev => prev + (isUpper ? key.toUpperCase() : key.toLowerCase()));
                break;
        }
    };

    const handleClose = (e: React.PointerEvent) => {
        e.preventDefault();
        document.getElementById('searchInput')?.blur();
        onClose();
    };

    const currentLayout = isNumeric ? LAYOUT_NUMBERS : LAYOUT_LETTERS;

    const keyBaseClass = "flex items-center justify-center border border-[#1a7a00] bg-[#020702] font-terminal font-bold transition-all hover:bg-[#1a7a00]/40 active:scale-95 active:bg-[#39ff14] active:text-black rounded-lg sm:rounded-xl overflow-hidden shadow-[0_0_5px_rgba(26,122,0,0.5)]";
    const textGlowClass = "text-[#39ff14] [text-shadow:0_0_8px_#39ff14,0_0_15px_#1a7a00]";

    return (
        <div ref={keyboardRef} className="fixed bottom-0 left-0 right-0 z-50 animate-[slideUp_0.3s_ease-out] border-t-2 border-[#1a7a00] bg-[#000500]/95 backdrop-blur-md p-2 pb-6 pt-3 shadow-[0_-10px_30px_rgba(57,255,20,0.15)] md:pb-4 select-none">
            <div className="mx-auto flex max-w-[800px] flex-col gap-2">
                {/* Header/Controls */}
                <div className="flex items-center justify-between px-2 mb-1">
                    <span className="text-[11px] text-[#1a7a00] tracking-widest font-terminal">[ VIRTUAL_KEYBOARD_MODE ]</span>
                    <button 
                        onPointerDown={handleClose} 
                        className="text-[11px] border border-[#1a7a00] px-3 py-1 text-[#39ff14] hover:bg-[#1a7a00]/30 active:bg-[#39ff14]/50 transition-colors rounded"
                    >
                        CERRAR
                    </button>
                </div>

                {/* Keys */}
                <div className="flex flex-col gap-2 px-1 relative w-full">
                    {currentLayout.map((row, rowIndex) => (
                        <div key={rowIndex} className="flex justify-center gap-1.5 sm:gap-2 w-full">
                            {row.map((key) => {
                                let content: React.ReactNode = isUpper ? key.toUpperCase() : key;
                                let keyWidthClass = "w-[9%] sm:w-12 h-11 sm:h-12 text-[20px] sm:text-[22px]"; // Default sizes for normal keys
                                
                                if (key === 'SHIFT') {
                                    content = isUpper ? '⬆' : '⇧';
                                    keyWidthClass = "w-[13.5%] sm:w-[15%] h-11 sm:h-12 text-[22px]";
                                } else if (key === 'BACKSPACE') {
                                    content = '⌫';
                                    keyWidthClass = "w-[13.5%] sm:w-[15%] h-11 sm:h-12 text-[18px]";
                                } else if (key === '#+=') {
                                    keyWidthClass = "w-[13.5%] sm:w-[15%] h-11 sm:h-12 text-[16px]";
                                }

                                return (
                                    <button
                                        key={key}
                                        onPointerDown={(e) => handleKeyPress(e, key)}
                                        className={`${keyBaseClass} ${keyWidthClass} ${textGlowClass}`}
                                    >
                                        <span className={key === 'SHIFT' && isUpper ? "text-[#80ff60] [text-shadow:0_0_12px_#80ff60]" : ""}>
                                            {content}
                                        </span>
                                    </button>
                                );
                            })}
                        </div>
                    ))}
                    
                    {/* Bottom Row */}
                    <div className="flex justify-center gap-1.5 sm:gap-2 w-full">
                        <button
                            onPointerDown={(e) => handleKeyPress(e, isNumeric ? 'ABC' : '123')}
                            className={`${keyBaseClass} w-[15%] sm:w-20 h-11 sm:h-12 text-[18px] sm:text-[20px] ${textGlowClass}`}
                        >
                            {isNumeric ? 'ABC' : '123'}
                        </button>
                        
                        <button
                            onPointerDown={(e) => handleKeyPress(e, ',')}
                            className={`${keyBaseClass} w-[10%] sm:w-14 h-11 sm:h-12 text-[24px] ${textGlowClass}`}
                        >
                            ,
                        </button>

                        <button
                            onPointerDown={(e) => handleKeyPress(e, 'SPACE')}
                            className={`${keyBaseClass} flex-grow max-w-[50%] h-11 sm:h-12 text-[16px] ${textGlowClass}`}
                        >
                            {/* Empty space bar like horizontal picture */}
                        </button>

                        <button
                            onPointerDown={(e) => handleKeyPress(e, '.')}
                            className={`${keyBaseClass} w-[10%] sm:w-14 h-11 sm:h-12 text-[24px] ${textGlowClass}`}
                        >
                            .
                        </button>

                        <button
                            onPointerDown={(e) => handleKeyPress(e, 'ENTER')}
                            className={`${keyBaseClass} w-[15%] sm:w-20 h-11 sm:h-12 text-[20px] sm:text-[24px] bg-[#1a7a00]/10 border-[#39ff14]/70 ${textGlowClass}`}
                        >
                            ✔
                        </button>
                    </div>
                </div>
            </div>
            
            <style>{`
                @keyframes slideUp {
                    from { transform: translateY(100%); opacity: 0; }
                    to { transform: translateY(0); opacity: 1; }
                }
            `}</style>
        </div>
    );
}

export default React.memo(VirtualKeyboard);
