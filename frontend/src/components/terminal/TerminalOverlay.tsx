function TerminalOverlay() {
    return (
        <>
            <div
                aria-hidden="true"
                className="pointer-events-none fixed inset-0 z-40 opacity-[0.5] bg-[repeating-linear-gradient(0deg,transparent,transparent_2px,rgba(0,255,0,0.04)_2px,rgba(0,255,0,0.04)_4px)] animate-scanlines"
            />
            <div
                aria-hidden="true"
                className="pointer-events-none fixed inset-0 z-30 bg-[radial-gradient(ellipse_at_center,transparent_60%,rgba(0,0,0,0.35)_100%)]"
            />
        </>
    );
}

export default TerminalOverlay;
