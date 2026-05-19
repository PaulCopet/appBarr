import { useEffect, useRef, useState } from 'react';
import { fetchMixxxQueue } from '../../services/musicCatalog';
import type { MixxxQueueTrack } from '../../services/musicCatalog';

const REFRESH_MS = 3500;

function displayTitle(track: MixxxQueueTrack): string {
    if (track.title.trim()) return track.title;
    const loc = track.location || '';
    const slash = Math.max(loc.lastIndexOf('/'), loc.lastIndexOf('\\'));
    const filename = loc.slice(slash + 1);
    const dot = filename.lastIndexOf('.');
    return dot > 0 ? filename.slice(0, dot) : filename || '(sin titulo)';
}

function QueuePanel() {
    const [tracks, setTracks] = useState<MixxxQueueTrack[]>([]);
    const [loading, setLoading] = useState(true);
    const abortRef = useRef<AbortController | null>(null);

    useEffect(() => {
        const load = async () => {
            abortRef.current?.abort();
            const ctrl = new AbortController();
            abortRef.current = ctrl;
            try {
                const data = await fetchMixxxQueue(ctrl.signal);
                if (!ctrl.signal.aborted) setTracks(data);
            } catch {
                // ignore abort / network errors between refreshes
            } finally {
                if (!ctrl.signal.aborted) setLoading(false);
            }
        };

        load();
        const id = setInterval(load, REFRESH_MS);
        return () => {
            clearInterval(id);
            abortRef.current?.abort();
        };
    }, []);

    return (
        <div className="flex min-h-0 flex-1 flex-col">
            <div className="flex gap-2 sm:gap-3 border border-b-0 border-[#1a7a00] bg-[rgba(0,20,0,0.86)] px-2 sm:px-3 py-1 text-[11px] text-[#1a7a00]">
                <span className="w-8 shrink-0">POS</span>
                <span className="flex-[3] min-w-0">TITULO</span>
                <span className="flex-[2] min-w-0 hidden sm:block">ARTISTA</span>
            </div>

            <div className="min-h-0 flex-1 overflow-y-auto border border-[#1a7a00] bg-[rgba(0,15,0,0.54)]">
                {loading ? (
                    <div className="p-5 text-center text-[13px] text-[#1a7a00]">
                        &gt; CARGANDO COLA... <span className="animate-blink">_</span>
                    </div>
                ) : tracks.length === 0 ? (
                    <div className="p-5 text-center text-[13px] text-[#1a7a00]">
                        &gt; COLA VACIA -- SELECCIONA UNA CANCION PARA AGREGAR _
                    </div>
                ) : (
                    tracks.map((track, i) => {
                        const isLast = i === tracks.length - 1;
                        const treeChar = isLast ? '└─' : '├─';
                        const title = displayTitle(track);
                        return (
                            <div
                                key={`${track.position}-${i}`}
                                className="flex w-full items-center gap-2 sm:gap-3 border-b border-[rgba(0,100,0,0.2)] px-2 sm:px-3 py-[9px] sm:py-[7px] text-[14px] sm:text-[13px]"
                            >
                                <span className="w-8 shrink-0 text-[11px] text-[#1a7a00]">
                                    {String(track.position).padStart(2, '0')}
                                </span>
                                <span className="flex-[3] min-w-0 truncate text-[#39ff14]">
                                    <span className="text-[#1a7a00] mr-1">{treeChar}</span>
                                    {title}
                                </span>
                                <span className="flex-[2] min-w-0 truncate text-[12px] text-[#1a7a00] hidden sm:block">
                                    {track.artist || '--'}
                                </span>
                            </div>
                        );
                    })
                )}
            </div>
        </div>
    );
}

export default QueuePanel;
