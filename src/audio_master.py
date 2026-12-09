"""
Masterização vocal de estúdio para documentário usando Spotify Pedalboard.
Transforma narração TTS crua (Edge-TTS ou Kokoro) em voz quente, encorpada,
equilibrada e com clareza cinematográfica.
"""

from pathlib import Path
import subprocess
import tempfile

try:
    import soundfile as sf
    from pedalboard import (
        Compressor,
        Gain,
        HighpassFilter,
        Limiter,
        LowShelfFilter,
        PeakFilter,
        Pedalboard,
    )
    PEDALBOARD_AVAILABLE = True
except Exception:
    PEDALBOARD_AVAILABLE = False


def master_voice_file(audio_path: Path) -> Path:
    """
    Aplica cadeia de masterização de estúdio (Spotify Pedalboard) in-place no arquivo de voz.
    - High-pass 80 Hz (remove sub-ruído)
    - Low-Shelf +2.8 dB @ 150 Hz (corpo grave de narrador de documentário)
    - Peak +1.8 dB @ 3.2 kHz (presença e inteligibilidade)
    - Compressor 2.8:1 (dinâmica uniforme)
    - Limiter -1.2 dB (zero distorção)
    """
    if not PEDALBOARD_AVAILABLE or not audio_path.exists():
        return audio_path

    try:
        with tempfile.TemporaryDirectory(prefix="vmaster_") as tmp:
            tmp_dir = Path(tmp)
            raw_wav = tmp_dir / "raw.wav"
            proc_wav = tmp_dir / "proc.wav"

            # Decodifica para WAV 48kHz mono/stereo limpo
            subprocess.run(
                [
                    "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-i", str(audio_path),
                    "-ar", "48000", "-ac", "1",
                    "-c:a", "pcm_s16le",
                    str(raw_wav),
                ],
                check=True,
                timeout=30,
            )

            audio, sr = sf.read(str(raw_wav), dtype="float32")
            board = Pedalboard(
                [
                    HighpassFilter(cutoff_frequency_hz=80.0),
                    LowShelfFilter(cutoff_frequency_hz=150.0, gain_db=2.8, q=0.7),
                    PeakFilter(cutoff_frequency_hz=3200.0, gain_db=1.8, q=1.0),
                    Compressor(threshold_db=-18.0, ratio=2.8, attack_ms=8.0, release_ms=120.0),
                    Gain(gain_db=1.6),
                    Limiter(threshold_db=-1.2, release_ms=60.0),
                ]
            )
            effected = board(audio, sr)
            sf.write(str(proc_wav), effected, sr, subtype="PCM_16")

            # Re-encoda no formato original (MP3 ou WAV) mantendo compatibilidade total
            out_tmp = audio_path.with_suffix(".mastered" + audio_path.suffix)
            if audio_path.suffix.lower() == ".mp3":
                cmd = [
                    "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-i", str(proc_wav),
                    "-c:a", "libmp3lame", "-b:a", "192k", "-ar", "48000",
                    str(out_tmp),
                ]
            else:
                cmd = [
                    "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-i", str(proc_wav),
                    "-c:a", "pcm_s16le", "-ar", "48000",
                    str(out_tmp),
                ]
            subprocess.run(cmd, check=True, timeout=30)
            out_tmp.replace(audio_path)
    except Exception as exc:
        print(f"[audio_master] Aviso: mantendo voz original ({exc})")

    return audio_path
