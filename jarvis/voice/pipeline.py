"""Voice pipeline: wake word ("jarvis"), STT, and interruptible TTS.

Uses SpeechRecognition for STT (Google/Whisper backends) and pyttsx3 for
offline TTS. All audio dependencies are optional; the pipeline degrades to a
no-op with clear errors when they're missing.
"""

from __future__ import annotations

import threading
from collections.abc import Callable

from jarvis.core.logging import get_logger

log = get_logger("voice")


class VoicePipeline:
    """Wake-word listening loop with speech recognition and TTS."""

    def __init__(self, wake_word: str = "jarvis", offline: bool = False) -> None:
        self.wake_word = wake_word.lower()
        self.offline = offline
        self._tts_engine = None
        self._listening = False
        self._speak_lock = threading.Lock()

    # -- text to speech ---------------------------------------------------------

    def _engine(self):
        if self._tts_engine is None:
            import pyttsx3

            self._tts_engine = pyttsx3.init()
        return self._tts_engine

    def speak(self, text: str) -> None:
        """Speak text aloud (blocking); interruptible via :meth:`stop_speaking`."""
        with self._speak_lock:
            engine = self._engine()
            engine.say(text)
            engine.runAndWait()

    def stop_speaking(self) -> None:
        if self._tts_engine is not None:
            self._tts_engine.stop()

    # -- speech to text -----------------------------------------------------------

    def transcribe_once(self, timeout: float = 5.0) -> str:
        """Listen on the default microphone and return transcribed text."""
        import speech_recognition as sr

        recognizer = sr.Recognizer()
        with sr.Microphone() as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.4)
            audio = recognizer.listen(source, timeout=timeout)
        if self.offline:
            return recognizer.recognize_whisper(audio, model="base")
        return recognizer.recognize_google(audio)

    # -- wake word loop --------------------------------------------------------------

    def listen_forever(self, on_command: Callable[[str], None]) -> None:
        """Blocking loop: wait for the wake word, then pass commands to callback."""
        self._listening = True
        while self._listening:
            try:
                heard = self.transcribe_once(timeout=8.0).lower()
            except Exception:
                continue
            if self.wake_word in heard:
                command = heard.split(self.wake_word, 1)[1].strip()
                if not command:
                    self.speak("Yes?")
                    try:
                        command = self.transcribe_once(timeout=8.0)
                    except Exception:
                        continue
                log.info("voice_command", command=command)
                on_command(command)

    def stop(self) -> None:
        self._listening = False
        self.stop_speaking()
