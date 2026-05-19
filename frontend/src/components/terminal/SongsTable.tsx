import React from 'react';
import type { IndexedSong } from '../../types/terminal';

type SongsTableProps = {
    songs: IndexedSong[];
    selectedIndex: number | null;
    onSelectSong: (index: number) => void;
};

function SongsTable({ songs, selectedIndex, onSelectSong }: SongsTableProps) {
    return (
        <div className="flex min-h-0 flex-1 flex-col">
            <div className="flex gap-2 sm:gap-3 border border-b-0 border-[#1a7a00] bg-[rgba(0,20,0,0.86)] px-2 sm:px-3 py-1 text-[11px] text-[#1a7a00]">
                <span className="flex-[3] min-w-0">./DATABASE/TRACKS/</span>
                <span className="flex-[2] min-w-0 max-[560px]:text-right">AUTHOR_ID</span>
                <span className="min-w-[46px] max-[760px]:hidden">SYS_YEAR</span>
            </div>

            <div className="min-h-0 flex-1 overflow-y-auto border border-[#1a7a00] bg-[rgba(0,15,0,0.54)]">
                {songs.length === 0 ? (
                    <div className="p-5 text-center text-[13px] text-[#1a7a00]">
                        &gt; ERROR: NO RECORDS FOUND. TRY ANOTHER QUERY. _
                    </div>
                ) : (
                    songs.map(({ song, index }) => {
                        const isSelected = selectedIndex === index;
                        const yearLabel = song.year ?? '----';
                        const isLast = index === songs.length - 1;
                        const treeChar = isLast ? '└─' : '├─';
                        const fakeSize = (4 + (song.title.length % 7) + (index % 4) * 0.5).toFixed(1) + 'M';

                        return (
                            <button
                                key={`${song.title}-${song.artist}-${index}`}
                                type="button"
                                onClick={() => onSelectSong(index)}
                                className={`touch-manipulation flex w-full items-center gap-2 sm:gap-3 border-b border-[rgba(0,100,0,0.2)] px-2 sm:px-3 py-[9px] sm:py-[7px] text-left text-[14px] sm:text-[13px] transition-colors focus:outline-none ${isSelected
                                    ? 'bg-[rgba(57,255,20,0.15)] text-[#80ff60] [text-shadow:0_0_10px_#39ff14]'
                                    : 'hover:bg-[rgba(57,255,20,0.08)] hover:text-[#80ff60] hover:[text-shadow:0_0_8px_#39ff14]'
                                    }`}
                            >
                                <span className="flex-[3] min-w-0 truncate text-left">
                                    <span className={`inline-block w-[1.5ch] font-bold ${isSelected ? 'animate-blink text-[#39ff14]' : 'text-transparent'}`}>
                                        {isSelected ? '>' : ''}
                                    </span>
                                    <span className={`mr-1 sm:mr-2 ${isSelected ? 'text-[#80ff60]' : 'text-[#1a7a00]'}`}>
                                        {treeChar} <span className="hidden sm:inline-block">[{fakeSize}]</span>
                                    </span>
                                    {song.title}
                                </span>
                                <span className="flex-[2] min-w-0 truncate text-[12px] text-[#1a7a00] max-[560px]:text-right">
                                    {song.artist}
                                </span>
                                <span className="min-w-[46px] text-[12px] text-[#1a7a00] max-[760px]:hidden">{yearLabel}</span>
                            </button>
                        );
                    })
                )}
            </div>
        </div>
    );
}

export default React.memo(SongsTable);
