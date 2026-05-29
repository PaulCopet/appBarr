import { useCallback, useEffect, useMemo, useState } from 'react';
import { enqueueDigitalDJTrack, fetchLibraryDisplayInfo, fetchMusicCatalog } from '../services/musicCatalog';
import type { IndexedSong, Song } from '../types/terminal';

const SEARCH_DEBOUNCE_MS = 220;
const AUTO_REFRESH_MS = 20_000;
const CATALOG_LIMIT = 500;

export const useRockTerminal = () => {
    const [query, setQuery] = useState('');
    const [songs, setSongs] = useState<Song[]>([]);
    const [totalSongs, setTotalSongs] = useState(0);
    const [hasMoreResults, setHasMoreResults] = useState(false);
    const [isLoading, setIsLoading] = useState(false);
    const [loadError, setLoadError] = useState<string | null>(null);
    const [detectedLibraryPath, setDetectedLibraryPath] = useState('(sin ruta configurada)');
    const [rootPathFilter, setRootPathFilter] = useState<string | undefined>(undefined);
    const [refreshTick, setRefreshTick] = useState(0);
    const [selectedIndex, setSelectedIndex] = useState<number | null>(null);
    const [echoMessage, setEchoMessage] = useState('');
    const [echoKey, setEchoKey] = useState(0);
    const [isPageVisible, setIsPageVisible] = useState(() => document.visibilityState === 'visible');
    const [isKeyboardVisible, setIsKeyboardVisible] = useState(false);
    const [queuedCount, setQueuedCount] = useState(0);

    useEffect(() => {
        const onVisibilityChange = () => {
            setIsPageVisible(document.visibilityState === 'visible');
        };

        document.addEventListener('visibilitychange', onVisibilityChange);

        return () => {
            document.removeEventListener('visibilitychange', onVisibilityChange);
        };
    }, []);

    const hasActiveQuery = query.trim().length > 0;
    const isInspectingSelection = selectedIndex !== null;
    const shouldAutoRefresh = isPageVisible && !hasActiveQuery && !isInspectingSelection;
    const rootPathForCatalog = rootPathFilter;

    useEffect(() => {
        if (!shouldAutoRefresh) {
            return;
        }

        const intervalId = window.setInterval(() => {
            setRefreshTick((current) => current + 1);
        }, AUTO_REFRESH_MS);

        return () => {
            window.clearInterval(intervalId);
        };
    }, [shouldAutoRefresh]);

    useEffect(() => {
        const controller = new AbortController();

        void (async () => {
            try {
                const info = await fetchLibraryDisplayInfo(controller.signal);
                setDetectedLibraryPath(info.displayPath || '(sin ruta configurada)');
                setRootPathFilter(info.rootPathFilter);
            } catch {
                setDetectedLibraryPath('(sin ruta configurada)');
                setRootPathFilter(undefined);
            }
        })();

        return () => {
            controller.abort();
        };
    }, [refreshTick]);

    useEffect(() => {
        const controller = new AbortController();
        const timeoutId = window.setTimeout(() => {
            void (async () => {
                setIsLoading(true);
                try {
                    const catalog = await fetchMusicCatalog({
                        query,
                        offset: 0,
                        limit: CATALOG_LIMIT,
                        rootPath: rootPathForCatalog,
                        signal: controller.signal,
                    });

                    setSongs(catalog.songs);
                    setTotalSongs(catalog.total);
                    setHasMoreResults(catalog.hasMore);
                    setLoadError(null);
                } catch (error) {
                    if (error instanceof DOMException && error.name === 'AbortError') {
                        return;
                    }

                    setSongs([]);
                    setTotalSongs(0);
                    setHasMoreResults(false);
                    setLoadError(error instanceof Error ? error.message : 'No se pudo cargar catalogo');
                } finally {
                    setIsLoading(false);
                }
            })();
        }, SEARCH_DEBOUNCE_MS);

        return () => {
            controller.abort();
            window.clearTimeout(timeoutId);
        };
    }, [query, refreshTick, rootPathForCatalog]);

    useEffect(() => {
        if (selectedIndex !== null && selectedIndex >= songs.length) {
            setSelectedIndex(null);
        }
    }, [selectedIndex, songs.length]);

    const selectedSong = selectedIndex === null ? null : songs[selectedIndex] ?? null;

    const filteredSongs = useMemo<IndexedSong[]>(() => {
        return songs.map((song, index) => ({ song, index }));
    }, [songs]);

    const showEcho = (message: string) => {
        setEchoMessage(message);
        setEchoKey((current) => current + 1);
    };

    const selectSong = useCallback((index: number | null) => {
        // En mobile/tablet el teclado virtual puede tapar el modal de confirmacion.
        if (index !== null) {
            setIsKeyboardVisible(prev => prev ? false : prev);
        }
        setSelectedIndex(index);
    }, []);

    const confirmSelection = async () => {
        if (!selectedSong) return;

        try {
            showEcho(`>> ENCOLANDO ${selectedSong.title.toUpperCase()} PARA AUTOMIX...`);

            // Cierra el teclado en caso de que estuviera abierto al confirmar
            if (isKeyboardVisible) {
                setIsKeyboardVisible(false);
            }

            await enqueueDigitalDJTrack(selectedSong.path);
            showEcho(`>> ENVIADA A AUTOMIX: ${selectedSong.title}`);
            setQueuedCount(c => c + 1);
        } catch (err) {
            console.error(err);
            const detail = err instanceof Error ? err.message : 'No se pudo encolar en DigitalDJ';
            showEcho(`>> [ERROR] ${detail.toUpperCase()}`);
        }

        setSelectedIndex(null);
    };

    return {
        query,
        setQuery,
        selectedIndex,
        selectedSong,
        totalSongs,
        filteredSongs,
        hasMoreResults,
        isLoading,
        loadError,
        detectedLibraryPath,
        echoMessage,
        echoKey,
        selectSong,
        confirmSelection,
        isKeyboardVisible,
        setIsKeyboardVisible,
        queuedCount,
    };
};
