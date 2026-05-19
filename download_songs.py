"""
download_songs.py
=================
Descarga las 50 canciones de la lista desde YouTube en formato MP4 (audio+video).
Requiere: pip install yt-dlp

Uso:
    python download_songs.py
    python download_songs.py --output "D:\Mi Musica"
    python download_songs.py --audio-only
"""

import argparse
import os
import sys
import time

# Fix encoding on Windows console
if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if sys.stderr and hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

try:
    import yt_dlp
except ImportError:
    print("[ERROR] yt-dlp no esta instalado. Ejecuta: pip install yt-dlp")
    sys.exit(1)


# ── Lista de 50 canciones ────────────────────────────────────────────────────

SONGS = [
    ("Bohemian Rhapsody", "Queen"),
    ("Billie Jean", "Michael Jackson"),
    ("Lose Yourself", "Eminem"),
    ("One", "Metallica"),
    ("No Woman, No Cry", "Bob Marley"),
    ("Take Five", "Dave Brubeck"),
    ("Respect", "Aretha Franklin"),
    ("Blue Monday", "New Order"),
    ("La Bamba", "Ritchie Valens"),
    ("Numb", "Linkin Park"),
    ("Get Lucky", "Daft Punk ft. Pharrell Williams"),
    ("Clocks", "Coldplay"),
    ("Strobe", "Deadmau5"),
    ("Summertime Sadness", "Lana Del Rey"),
    ("Vivaldi Las Cuatro Estaciones Verano", "Itzhak Perlman"),
    ("Despacito", "Luis Fonsi ft. Daddy Yankee"),
    ("Waka Waka", "Shakira"),
    ("Stayin Alive", "Bee Gees"),
    ("Riders on the Storm", "The Doors"),
    ("Levels", "Avicii"),
    ("La Vie en Rose", "Edith Piaf"),
    ("Gasolina", "Daddy Yankee"),
    ("Enter Sandman", "Metallica"),
    ("Superstition", "Stevie Wonder"),
    ("Clandestino", "Manu Chao"),
    ("In the End", "Linkin Park"),
    ("Titanium", "David Guetta ft. Sia"),
    ("Hotel California", "Eagles"),
    ("Baila Morena", "Hector y Tito"),
    ("Sandstorm", "Darude"),
    ("Jolene", "Dolly Parton"),
    ("The Girl from Ipanema", "Antonio Carlos Jobim"),
    ("Smells Like Teen Spirit", "Nirvana"),
    ("Teardrop", "Massive Attack"),
    ("La Gota Fria", "Carlos Vives"),
    ("Oye Como Va", "Santana"),
    ("Around the World", "Daft Punk"),
    ("Ring of Fire", "Johnny Cash"),
    ("Suavemente", "Elvis Crespo"),
    ("Besame Mucho", "Andrea Bocelli"),
    ("Mr Brightside", "The Killers"),
    ("Callaita", "Bad Bunny"),
    ("La Cumbia del Mole", "Lila Downs"),
    ("Get Right", "Jennifer Lopez"),
    ("One Love", "Bob Marley"),
    ("Da Ya Think Im Sexy", "Rod Stewart"),
    ("Chop Suey", "System of a Down"),
    ("Lean On", "Major Lazer ft DJ Snake"),
    ("Aint No Sunshine", "Bill Withers"),
    ("Clarity", "Zedd ft Foxes"),
]


def download_songs(output_dir: str, audio_only: bool = False) -> None:
    os.makedirs(output_dir, exist_ok=True)

    # Plantilla del nombre de archivo: "01 - Artista - Cancion.mp4"
    outtmpl = os.path.join(output_dir, "%(autonumber)02d - %(artist,uploader)s - %(title)s.%(ext)s")

    base_opts = {
        "outtmpl": outtmpl,
        "default_search": "ytsearch1",  # busca en YouTube y toma el primer resultado
        "noplaylist": True,
        "quiet": False,
        "no_warnings": False,
        "ignoreerrors": True,          # continua si una cancion falla
        "sleep_interval": 2,           # pausa entre descargas para no ser bloqueado
        "max_sleep_interval": 5,
        "retries": 3,
        "socket_timeout": 30,
    }

    if audio_only:
        # Solo audio en MP4 (m4a)
        base_opts.update({
            "format": "bestaudio[ext=m4a]/bestaudio",
            "postprocessors": [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "m4a",
            }],
        })
    else:
        # Video + Audio en MP4
        base_opts.update({
            "format": "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
            "merge_output_format": "mp4",
        })

    total = len(SONGS)
    success = 0
    failed = []

    print(f"\n{'='*60}")
    print(f"  Descargando {total} canciones en: {output_dir}")
    print(f"  Formato: {'Solo audio (m4a)' if audio_only else 'Video MP4'}")
    print(f"{'='*60}\n")

    for i, (title, artist) in enumerate(SONGS, start=1):
        query = f"{artist} - {title} official"
        print(f"\n[{i}/{total}] Buscando: {artist} - {title}")
        print(f"           Query: {query}")

        opts = {**base_opts, "autonumber_start": i}

        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.download([query])
            success += 1
            print(f"           [OK] Descargado correctamente")
        except Exception as e:
            failed.append((i, artist, title, str(e)))
            print(f"           [FAIL] Error: {e}")

    # ── Resumen final ─────────────────────────────────────────────────────
    print(f"\n{'='*60}")
    print(f"  RESUMEN")
    print(f"  Exitosas: {success}/{total}")
    print(f"  Fallidas: {len(failed)}/{total}")

    if failed:
        print(f"\n  Canciones con error:")
        for num, artist, title, err in failed:
            print(f"    {num}. {artist} - {title}")
            print(f"       -> {err[:80]}")

    print(f"{'='*60}\n")
    print(f"Archivos guardados en: {output_dir}")


def main():
    parser = argparse.ArgumentParser(description="Descarga 50 canciones de YouTube en MP4")
    parser.add_argument(
        "--output", "-o",
        default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "canciones"),
        help="Carpeta donde guardar las descargas (default: ./canciones)",
    )
    parser.add_argument(
        "--audio-only", "-a",
        action="store_true",
        help="Descargar solo audio (m4a) en vez de video completo (mp4)",
    )
    args = parser.parse_args()

    download_songs(output_dir=args.output, audio_only=args.audio_only)


if __name__ == "__main__":
    main()
