import { useEffect, useState } from 'react';
import {
  BirthdayLanding,
  EchoMessage,
  LockScreen,
  QueuePanel,
  ResultsCounter,
  SearchPrompt,
  SelectedTrackModal,
  SongsTable,
  StatusBar,
  TerminalHeader,
  TerminalOverlay,
  VirtualKeyboard
} from './components/terminal';
import { useRockTerminal } from './hooks/useRockTerminal';

const LOCK_THRESHOLD = 5;

function App() {
  const [showLanding, setShowLanding] = useState(true);
  const [showLock, setShowLock] = useState(false);
  const [showQueue, setShowQueue] = useState(false);
  const [lastLockedCount, setLastLockedCount] = useState(0);

  const {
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
  } = useRockTerminal();

  useEffect(() => {
    if (queuedCount > 0 && queuedCount % LOCK_THRESHOLD === 0 && queuedCount !== lastLockedCount && !showLock) {
      setShowLock(true);
      setLastLockedCount(queuedCount);
    }
  }, [queuedCount, lastLockedCount, showLock]);

  const handleUnlock = () => {
    setShowLock(false);
    setShowLanding(true);
  };

  useEffect(() => {
    const hasFinePointer = window.matchMedia('(any-pointer: fine)').matches;
    const hasCoarsePointer = window.matchMedia('(any-pointer: coarse)').matches;
    const isSmallViewport = window.matchMedia('(max-width: 1024px)').matches;
    const shouldEnableAutoFullscreen = hasCoarsePointer && isSmallViewport && !hasFinePointer;

    if (!shouldEnableAutoFullscreen) {
      return;
    }

    const root = document.documentElement as HTMLElement & {
      webkitRequestFullscreen?: () => Promise<void> | void;
    };
    const documentWithWebkit = document as Document & { webkitFullscreenElement?: Element | null };

    const requestFullscreen = async () => {
      if (document.fullscreenElement || documentWithWebkit.webkitFullscreenElement) {
        return true;
      }

      try {
        if (root.requestFullscreen) {
          await root.requestFullscreen();
          return true;
        }
      } catch {
        // Ignore blocked requests in browsers with stricter fullscreen policies.
      }

      try {
        await root.webkitRequestFullscreen?.();
        return true;
      } catch {
        // Ignore unsupported webkit fullscreen API.
      }

      return false;
    };

    const removeListeners = () => {
      window.removeEventListener('click', onFirstInteraction, true);
      window.removeEventListener('touchend', onFirstInteraction, true);
    };

    const onFirstInteraction = async () => {
      // Intento unico: evita interceptar todos los clicks/touches si fullscreen falla.
      removeListeners();
      await requestFullscreen();
    };

    window.addEventListener('click', onFirstInteraction, true);
    window.addEventListener('touchend', onFirstInteraction, true);
    return () => {
      removeListeners();
    };
  }, []);

  return (
    <div className="relative h-[100dvh] overflow-hidden bg-[radial-gradient(circle_at_10%_20%,#0a1907_0%,#030d02_45%,#020702_100%)] text-[#39ff14]">
      {showLock && <LockScreen onUnlock={handleUnlock} />}
      {showLanding && <BirthdayLanding onClose={() => setShowLanding(false)} />}
      <TerminalOverlay />

      <main className="relative z-20 mx-auto flex h-full w-full max-w-[920px] flex-col overflow-hidden px-2 py-2 sm:px-5 sm:py-4 animate-boot-up">
        <TerminalHeader totalSongs={totalSongs} detectedLibraryPath={detectedLibraryPath} isOffline={!!loadError} onStatusClick={() => setShowLanding(true)} />
        <SearchPrompt
          query={query}
          onQueryChange={setQuery}
          onFocus={() => setIsKeyboardVisible(true)}
          onBlur={() => setIsKeyboardVisible(false)}
        />

        <div className="flex min-h-0 flex-1 flex-col">
          <div className="flex items-center justify-between">
            <ResultsCounter
              totalSongs={totalSongs}
              filteredCount={filteredSongs.length}
              isLoading={isLoading}
              hasMoreResults={hasMoreResults}
            />
            <div className="flex gap-3 pr-1 text-[11px] shrink-0">
              <button
                type="button"
                onClick={() => setShowQueue(false)}
                className={`tracking-[1px] transition-colors ${!showQueue ? 'text-[#39ff14] [text-shadow:0_0_6px_#39ff14]' : 'text-[#1a7a00] hover:text-[#39ff14]'}`}
              >
                CATALOGO
              </button>
              <button
                type="button"
                onClick={() => setShowQueue(true)}
                className={`tracking-[1px] transition-colors ${showQueue ? 'text-[#39ff14] [text-shadow:0_0_6px_#39ff14]' : 'text-[#1a7a00] hover:text-[#39ff14]'}`}
              >
                COLA
              </button>
            </div>
          </div>
          {loadError && !showQueue ? (
            <p className="mb-2 border border-[#8a1f1f] bg-[rgba(48,9,9,0.6)] px-3 py-2 text-[12px] text-[#ff6f6f]">
              {`ERROR API: ${loadError}`}
            </p>
          ) : null}
          {showQueue ? (
            <QueuePanel />
          ) : (
            <SongsTable
              songs={filteredSongs}
              selectedIndex={selectedIndex}
              onSelectSong={selectSong}
            />
          )}
        </div>

        <SelectedTrackModal
          selectedSong={selectedSong}
          onConfirm={confirmSelection}
          onClose={() => selectSong(null)}
        />
        <EchoMessage message={echoMessage} echoKey={echoKey} />
        <StatusBar />

        <VirtualKeyboard
          isVisible={isKeyboardVisible}
          onQueryChange={setQuery}
          onClose={() => setIsKeyboardVisible(false)}
        />
      </main>
    </div>
  );
}

export default App;
