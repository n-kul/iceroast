
import queue
import threading
import numpy as np

from faster_whisper import WhisperModel


class ASRWorker:
    """
    Runs Faster-Whisper in a dedicated background thread.

    Audio is submitted by the VAD listener and processed sequentially.
    Microphone capture never waits for transcription.
    """

    def __init__(
        self,
        on_transcript,
        on_state=None,
        model_size="base",
        model_path=r"E:\AI\ICEROAST\Voice\Whisper",
        language="en",
    ):
        self.on_transcript = on_transcript
        self.on_state = on_state

        self.model_size = model_size
        self.model_path = model_path
        self.language = language

        self.audio_queue = queue.Queue(maxsize=10)
        self.stop_event = threading.Event()
        self.thread = None
        self.model = None

        self.dropped_segments = 0

    def _report_state(self, message):
        if self.on_state:
            try:
                self.on_state(message)
            except Exception as exc:
                print(f"ASR state callback error: {exc}")

    def start(self):
        if self.thread and self.thread.is_alive():
            return

        self.stop_event.clear()
        self.thread = threading.Thread(
            target=self._run,
            name="ICEROAST-ASR",
            daemon=True,
        )
        self.thread.start()

    def submit(self, audio):
        """Submit an int16 NumPy audio array without blocking VAD."""

        if self.stop_event.is_set():
            return False

        audio = np.asarray(audio, dtype=np.int16).copy()

        if audio.size == 0:
            return False

        try:
            self.audio_queue.put_nowait(audio)
            return True
        except queue.Full:
            self.dropped_segments += 1
            self._report_state("ASR queue full: segment dropped")
            return False

    def _transcribe(self, audio):
        audio_float = audio.astype(np.float32) / 32768.0

        segments, info = self.model.transcribe(
            audio_float,
            language=self.language,
            beam_size=3,
            vad_filter=False,
        )

        segments = list(segments)

        transcript = " ".join(
            segment.text.strip()
            for segment in segments
        ).strip()

        if not transcript:
            self._report_state("Empty transcription")
            return

        avg_log_prob = (
            sum(s.avg_logprob for s in segments) / len(segments)
            if segments else None
        )

        no_speech_prob = (
            sum(s.no_speech_prob for s in segments) / len(segments)
            if segments else None
        )

        result = {
            "text": transcript,
            "language": info.language,
            "duration": len(audio) / 16000,
            "avg_logprob": avg_log_prob,
            "no_speech_prob": no_speech_prob,
        }

        self.on_transcript(result)

    def _run(self):
        try:
            self._report_state("Loading Whisper model")

            self.model = WhisperModel(
                self.model_size,
                device="cpu",
                compute_type="int8",
                download_root=self.model_path,
            )

            self._report_state("ASR ready")

            while not self.stop_event.is_set():
                try:
                    audio = self.audio_queue.get(timeout=0.2)
                except queue.Empty:
                    continue

                try:
                    self._report_state("Transcribing")
                    self._transcribe(audio)
                except Exception as exc:
                    self._report_state(f"Transcription error: {exc}")
                    print(f"ASR transcription error: {exc}")
                finally:
                    self.audio_queue.task_done()

        except Exception as exc:
            self._report_state(f"ASR worker error: {exc}")
            print(f"ASR worker error: {exc}")

        finally:
            self._report_state("ASR stopped")

    def stop(self, timeout=10):
        self.stop_event.set()

        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=timeout)

        self._report_state("Stopped")
