import type { Song } from '../types/terminal';

type CatalogApiSong = {
    title?: unknown;
    artist?: unknown;
    year?: unknown;
    filename?: unknown;
    path?: unknown;
};

type CatalogApiResponse = {
    pagination?: {
        total?: unknown;
        has_more?: unknown;
    };
    songs?: CatalogApiSong[];
};

type FetchMusicCatalogParams = {
    query: string;
    offset?: number;
    limit?: number;
    rootPath?: string;
    signal?: AbortSignal;
};

type FetchMusicCatalogResult = {
    songs: Song[];
    total: number;
    hasMore: boolean;
};

type MusicConfigResponse = {
    library_path?: unknown;
    library_paths?: unknown;
};

type LatestScanResponse = {
    status?: unknown;
    root_path?: unknown;
};

type LibraryDisplayInfo = {
    displayPath: string;
    rootPathFilter: string | undefined;
};

const API_BASE = (() => {
    const configured = import.meta.env.VITE_NODE_API_URL;
    if (typeof configured !== 'string') {
        return '';
    }

    const normalized = configured.trim();
    return normalized.replace(/\/+$/, '');
})();

const toSafeText = (value: unknown, fallback: string) => {
    if (typeof value !== 'string') {
        return fallback;
    }

    const normalized = value.trim();
    return normalized || fallback;
};

const toSafeYear = (value: unknown): number | null => {
    if (typeof value === 'number' && Number.isFinite(value)) {
        return Math.trunc(value);
    }

    if (typeof value === 'string') {
        const parsed = Number.parseInt(value, 10);
        if (Number.isFinite(parsed)) {
            return parsed;
        }
    }

    return null;
};

const normalizeSong = (item: CatalogApiSong): Song => {
    const fallbackTitle = toSafeText(item.filename, 'Sin titulo');
    const path = toSafeText(item.path, '');

    return {
        title: toSafeText(item.title, fallbackTitle),
        artist: toSafeText(item.artist, 'Unknown Artist'),
        year: toSafeYear(item.year),
        path,
    };
};

const buildCatalogUrl = ({ query, offset = 0, limit = 500, rootPath }: FetchMusicCatalogParams) => {
    const pathname = API_BASE ? `${API_BASE}/api/music/catalog` : '/api/music/catalog';
    const url = new URL(pathname, window.location.origin);

    url.searchParams.set('q', query);
    url.searchParams.set('offset', String(Math.max(0, offset)));
    url.searchParams.set('limit', String(Math.max(1, limit)));
    url.searchParams.set('sort', 'title');
    url.searchParams.set('dedupe', 'true');

    const normalizedRootPath = typeof rootPath === 'string' ? rootPath.trim() : '';
    if (normalizedRootPath) {
        url.searchParams.set('root_path', normalizedRootPath);
    }

    return url;
};

const parseTotal = (response: CatalogApiResponse, fallback: number) => {
    const total = response.pagination?.total;
    if (typeof total === 'number' && Number.isFinite(total)) {
        return Math.trunc(total);
    }

    return fallback;
};

const parseHasMore = (response: CatalogApiResponse) => {
    return Boolean(response.pagination?.has_more);
};

const buildApiUrl = (path: string) => {
    const pathname = API_BASE ? `${API_BASE}${path}` : path;
    return new URL(pathname, window.location.origin);
};

const buildQueueEndpointCandidates = (path: string): URL[] => {
    const seen = new Set<string>();
    const candidates: URL[] = [];

    const addCandidate = (url: URL) => {
        const key = url.toString();
        if (seen.has(key)) {
            return;
        }
        seen.add(key);
        candidates.push(url);
    };

    // Ruta principal (proxy de Vite/Node o URL configurada).
    addCandidate(buildApiUrl(path));

    const host = window.location.hostname;
    const directBases = [
        `http://${host}:3000`,
        `http://${host}:8000`,
        'http://127.0.0.1:3000',
        'http://127.0.0.1:8000',
        'http://localhost:3000',
        'http://localhost:8000',
    ];

    directBases.forEach((base) => {
        const normalizedBase = base.replace(/\/+$/, '');
        addCandidate(new URL(`${normalizedBase}${path}`));
    });

    return candidates;
};

const fetchApiJson = async <T>(path: string, signal?: AbortSignal): Promise<T> => {
    const response = await fetch(buildApiUrl(path), {
        method: 'GET',
        headers: {
            Accept: 'application/json',
        },
        signal,
    });

    if (!response.ok) {
        throw new Error(`Request failed (${response.status})`);
    }

    return (await response.json()) as T;
};

export const fetchLibraryDisplayInfo = async (signal?: AbortSignal): Promise<LibraryDisplayInfo> => {
    const [config, latestScan] = await Promise.all([
        fetchApiJson<MusicConfigResponse>('/api/music/config', signal),
        fetchApiJson<LatestScanResponse>('/api/music/scan/latest', signal),
    ]);

    const rawPaths = config.library_paths;
    const paths: string[] = Array.isArray(rawPaths)
        ? rawPaths.map((p) => toSafeText(p, '')).filter(Boolean)
        : [];

    if (paths.length === 0) {
        const single = toSafeText(config.library_path, '');
        if (single) paths.push(single);
    }

    const latestScanStatus = toSafeText(latestScan.status, '');
    const latestScanRoot = toSafeText(latestScan.root_path, '');

    if (paths.length > 1) {
        return { displayPath: `${paths.length} carpetas`, rootPathFilter: undefined };
    }

    if (latestScanStatus && latestScanStatus !== 'not_started' && latestScanRoot) {
        return { displayPath: latestScanRoot, rootPathFilter: latestScanRoot };
    }

    const single = paths[0];
    if (single) {
        return { displayPath: single, rootPathFilter: single };
    }

    return { displayPath: '(sin ruta configurada)', rootPathFilter: undefined };
};

export const fetchDetectedLibraryPath = async (signal?: AbortSignal): Promise<string> => {
    const info = await fetchLibraryDisplayInfo(signal);
    return info.displayPath;
};

export const fetchMusicCatalog = async (
    params: FetchMusicCatalogParams,
): Promise<FetchMusicCatalogResult> => {
    const url = buildCatalogUrl(params);
    const response = await fetch(url, {
        method: 'GET',
        headers: {
            Accept: 'application/json',
        },
        signal: params.signal,
    });

    if (!response.ok) {
        let detail = `No se pudo cargar catalogo (${response.status})`;
        try {
            const errorPayload = (await response.json()) as { detail?: unknown };
            if (typeof errorPayload.detail === 'string' && errorPayload.detail.trim()) {
                detail = errorPayload.detail;
            }
        } catch {
            // Ignora payloads invalidos y usa el mensaje por defecto.
        }

        throw new Error(detail);
    }

    const payload = (await response.json()) as CatalogApiResponse;
    const songs = Array.isArray(payload.songs)
        ? payload.songs.map((item) => normalizeSong(item))
        : [];

    const hasMore = parseHasMore(payload);
    const total = parseTotal(payload, songs.length);

    return {
        songs,
        total,
        hasMore,
    };
};

type MixxxQueueTrack = { position: number; title: string; artist: string; location: string };
type MixxxQueueResponse = { tracks: MixxxQueueTrack[]; total: number; db_found?: boolean };

export type { MixxxQueueTrack };

export const fetchMixxxQueue = async (signal?: AbortSignal): Promise<MixxxQueueTrack[]> => {
    const data = await fetchApiJson<MixxxQueueResponse>('/api/mixxx/queue', signal);
    return Array.isArray(data.tracks) ? data.tracks : [];
};

export const enqueueDigitalDJTrack = async (path: string, signal?: AbortSignal): Promise<void> => {
    const normalizedPath = path.trim();
    if (!normalizedPath) {
        throw new Error('La cancion seleccionada no incluye ruta de archivo');
    }

    const body = JSON.stringify({ path: normalizedPath, target: 'end' });
    const candidates = buildQueueEndpointCandidates('/api/music/queue');
    let lastNetworkError = '';

    for (const candidate of candidates) {
        try {
            const response = await fetch(candidate, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    Accept: 'application/json',
                },
                body,
                signal,
            });

            if (response.ok) {
                return;
            }

            let detail = `No se pudo enviar la cancion a DigitalDJ (${response.status})`;
            try {
                const errorPayload = (await response.json()) as { detail?: unknown };
                if (typeof errorPayload.detail === 'string' && errorPayload.detail.trim()) {
                    detail = errorPayload.detail;
                }
            } catch {
                // Mantiene el mensaje por defecto si no viene JSON valido.
            }

            // Errores funcionales del backend: se reportan de inmediato.
            if (response.status !== 502 && response.status !== 503 && response.status !== 504) {
                throw new Error(detail);
            }

            lastNetworkError = `${candidate.toString()} -> ${detail}`;
        } catch (error) {
            if (error instanceof DOMException && error.name === 'AbortError') {
                throw error;
            }

            lastNetworkError = `${candidate.toString()} -> ${error instanceof Error ? error.message : 'Error de red'}`;
        }
    }

    throw new Error(lastNetworkError || 'No se pudo enviar la cancion a DigitalDJ');
};
