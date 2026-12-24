"""Optional offline microphone capture and Croatian Whisper transcription.

The microphone dependencies and model are deliberately optional. Nothing is
installed or downloaded automatically by the desktop application.
"""
from __future__ import annotations

import os
import tempfile
import threading
import wave
from pathlib import Path
from typing import Any


DEFAULT_VOICE_MODEL = (
    Path(os.environ.get("LOCALAPPDATA", Path.home()))
    / "EVA" / "voice-models" / "faster-whisper-tiny"
)


def normalize_transcription(segments: Any) -> str:
    """Join Whisper segments into one clean input string."""
    parts = []
    for segment in segments:
        text = getattr(segment, "text", "")
        if isinstance(text, str) and text.strip():
            parts.append(text.strip())
    return " ".join(parts).strip()


class OfflineVoiceInput:
    """Record from the default microphone and transcribe locally with Whisper."""

    def __init__(self, model_path: Path = DEFAULT_VOICE_MODEL):
        self.model_path = Path(model_path)
        self._stream = None
        self._chunks: list[bytes] = []
        self._lock = threading.Lock()
        self._sample_rate = 16000
        self._channels = 1

    @property
    def recording(self) -> bool:
        return self._stream is not None

    def start(self) -> None:
        if self.recording:
            raise RuntimeError("Microphone recording is already active")
        try:
            import sounddevice as sd
        except ImportError as exc:
            raise RuntimeError(
                "Nedostaje sounddevice. Pokreni Install-EVA-Voice.ps1."
            ) from exc

        self._chunks = []

        def capture(indata, frames, timing, status):
            if status:
                # Device overflow/underflow is non-fatal; captured audio is retained.
                pass
            with self._lock:
                self._chunks.append(bytes(indata))

        try:
            self._stream = sd.InputStream(
                samplerate=self._sample_rate,
                channels=self._channels,
                dtype="int16",
                callback=capture,
            )
            self._stream.start()
        except Exception:
            self._stream = None
            raise

    def stop_and_transcribe(self) -> str:
        if self._stream is None:
            raise RuntimeError("Microphone recording is not active")
        stream, self._stream = self._stream, None
        try:
            stream.stop()
        finally:
            stream.close()

        with self._lock:
            audio = b"".join(self._chunks)
            self._chunks = []
        if not audio:
            raise RuntimeError("Mikrofon nije zabilježio zvuk.")

        if not self.model_path.is_dir():
            raise RuntimeError(
                "Lokalni Whisper model nije instaliran. Pokreni "
                "Install-EVA-Voice.ps1; aplikacija ne preuzima modele sama."
            )
        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:
            raise RuntimeError(
                "Nedostaje faster-whisper. Pokreni Install-EVA-Voice.ps1."
            ) from exc

        temporary_path = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as handle:
                temporary_path = Path(handle.name)
            with wave.open(str(temporary_path), "wb") as wav:
                wav.setnchannels(self._channels)
                wav.setsampwidth(2)
                wav.setframerate(self._sample_rate)
                wav.writeframes(audio)

            model = WhisperModel(
                str(self.model_path),
                device="cpu",
                compute_type="int8",
                cpu_threads=max(1, os.cpu_count() or 1),
                local_files_only=True,
            )
            segments, _info = model.transcribe(
                str(temporary_path),
                language="hr",
                vad_filter=True,
                beam_size=1,
            )
            result = normalize_transcription(segments)
            if not result:
                raise RuntimeError("Nije prepoznat govor. Pokušaj ponovno.")
            return result
        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)
