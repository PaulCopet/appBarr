import { useState } from 'react';

type SearchPromptProps = {
    query: string;
    onQueryChange: (value: string) => void;
    onFocus?: () => void;
    onBlur?: () => void;
};

function SearchPrompt({ query, onQueryChange, onFocus, onBlur }: SearchPromptProps) {
    const [isFocused, setIsFocused] = useState(false);

    const handleFocus = () => { setIsFocused(true); onFocus?.(); };
    const handleBlur  = () => { setIsFocused(false); onBlur?.(); };

    const inputClass = isFocused
        ? 'bg-transparent text-[#80ff60] border-[#39ff14] placeholder:text-[#1a7a00]/50 [caret-color:#39ff14]'
        : 'bg-[#39ff14] text-[#020702] border-[#1a7a00] placeholder:text-[#0d4400] [caret-color:#020702]';

    return (
        <section className="mb-3 ">
            <p className="mb-2 text-[11px] tracking-[1px] text-[#1a7a00] sm:text-[12px]">
                [session@tty0] comando interactivo
            </p>

            <label htmlFor="searchInput" className="sr-only">
                Buscar cancion o artista en la terminal
            </label>

            <div className="flex flex-col text-[14px] leading-relaxed">
                <div className=" font-terminal-display text-[20px] leading-none text-[#80ff60] [text-shadow:0_0_8px_#39ff14] sm:text-[22px] animate-text-pulse">
                    root@rock:/db/rock_songs.db#
                </div>

                <div className="flex w-full items-center">
                    <span className="mr-2 whitespace-nowrap text-[#39ff14]">$ grep -i</span>
                    <span className="text-[#1a7a00]">&quot;</span>

                    <div className="relative flex flex-1 items-center px-1">
                        <input
                            id="searchInput"
                            type="text"
                            value={query}
                            onChange={(event) => onQueryChange(event.target.value)}
                            onFocus={handleFocus}
                            onBlur={handleBlur}
                            onClick={handleFocus}
                            placeholder="queen | ac/dc"
                            autoComplete="off"
                            spellCheck={false}
                            inputMode="none"
                            className={`w-full border-b-2 px-2 pt-1 text-[20px] outline-none sm:text-[22px] [caret-shape:underscore] transition-[background-color,color,border-color] duration-300 ease-in-out ${inputClass}`}
                        />
                    </div>
                    <span className="text-[#1a7a00]">&quot;</span>
                </div>
            </div>
        </section>
    );
}

export default SearchPrompt;
