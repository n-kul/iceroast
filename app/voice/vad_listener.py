
import queue
import threading
import time
from collections import deque
from typing import Callable, Optional

import numpy as np
import sounddevice as sd
import webrtcvad


class VADListener:
    """
    Background microphone listener using WebRTC Voice Activity Detection.

    Audio format:
        16,000 Hz
        Mono
        16-bit PCM
        20 ms frames (320 samples)

    on_speech receives a NumPy int16 array containing one speech segment.
    """

    SAMPLE_RATE = 16000
    FRAME_DURATION_MS = 20
    FRAME_SAMPLES = 320
    FRAME_BYTES = FRAME_SAMPLES * 2

    def __init__(
        self,
        on_speech: Callable[[np.ndarray], None],
        on_state: Optional[Callable[[str], None]] = None,
        device=None,
        aggressiveness: int = 2,
    ):
        self.on_speech = on_speech
        self.on_state = on_state
        self.device = device

        self.vad = webrtcvad.Vad(aggressiveness)

        self.audio_queue = queue.Queue(maxsize=100)
        self.stop_event = threading.Event()
        self.thread = None

        # Detection tuning
        self.pre_roll_frames = 10       # 200 ms
        self.start_threshold = 3        # 60 ms of detected speech
        self.end_silence_frames = 30    # 600 ms of silence
        self.min_speech_frames = 10     # 200 ms minimum speech
        self.max_segment_frames = 750   # 15 seconds maximum

        self.pre_roll = deque(maxlen=self.pre_roll_frames)
        self.segment = []

        self.speech_active = False
        self.voiced_frames = 0
        self.silence_frames = 0
        self.dropped_frames = 0

    def _report_state(self, message):
        if self.on_state:
            try:
                self.on_state(message)
            except Exception as exc:
                print(f"VAD state callback error: {exc}")

    def _audio_callback(self, indata, frames, time_info, status):
        if status:
            print(f"Microphone status: {status}")

        try:
            audio_bytes = indata[:, 0].tobytes()
            self.audio_queue.put_nowait(audio_bytes)
        except queue.Full:
            self.dropped_frames += 1

    def start(self):
        if self.thread and self.thread.is_alive():
            return

        self.stop_event.clear()
        self.thread = threading.Thread(
            target=self._run,
            name="ICEROAST-VAD",
            daemon=True,
        )
        self.thread.start()

    def stop(self):
        self.stop_event.set()

        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=3)

        self._reset_detection()
        self._report_state("Stopped")

    def _reset_detection(self):
        self.pre_roll.clear()
        self.segment.clear()
        self.speech_active = False
        self.voiced_frames = 0
        self.silence_frames = 0

    def _process_frame(self, frame):
        try:
            is_speech = self.vad.is_speech(frame, self.SAMPLE_RATE)
        except Exception as exc:
            print(f"VAD frame error: {exc}")
            return

        if not self.speech_active:
            self.pre_roll.append(frame)

            if is_speech:
                self.voiced_frames += 1
            else:
                self.voiced_frames = 0

            if self.voiced_frames >= self.start_threshold:
                self.speech_active = True
                self.silence_frames = 0

                self.segment = list(self.pre_roll)
                self._report_state("Speech detected")

        else:
            self.segment.append(frame)

            if is_speech:
                self.silence_frames = 0
                self.voiced_frames += 1
            else:
                self.silence_frames += 1

            segment_too_long = (
                len(self.segment) >= self.max_segment_frames
            )

            speech_finished = (
                self.silence_frames >= self.end_silence_frames
            )

            if speech_finished or segment_too_long:
                self._finish_segment()

    
    def _finish_segment(self):
        # Make an independent copy before resetting detection state.
        segment = list(self.segment)
        voiced_frames = self.voiced_frames

        self._reset_detection()

        if not segment or voiced_frames < self.min_speech_frames:
            self._report_state("Listening")
            return

        audio = np.frombuffer(
            b"".join(segment),
            dtype=np.int16,
        ).copy()

        if audio.size == 0:
            self._report_state("Listening")
            return

        self._report_state("Speech captured")

        try:
            self.on_speech(audio)
        except Exception as exc:
            print(f"Speech callback error: {exc}")

        self._report_state("Listening")

    def _run(self):
        self._report_state("Starting microphone")

        try:
            with sd.InputStream(
                device=self.device,
                samplerate=self.SAMPLE_RATE,
                channels=1,
                dtype="int16",
                blocksize=self.FRAME_SAMPLES,
                callback=self._audio_callback,
            ):
                self._report_state("Listening")

                while not self.stop_event.is_set():
                    try:
                        frame = self.audio_queue.get(timeout=0.1)
                    except queue.Empty:
                        continue

                    if len(frame) == self.FRAME_BYTES:
                        self._process_frame(frame)

            self._report_state("Stopped")

        except Exception as exc:
            self._report_state(f"Microphone error: {exc}")
            print(f"VAD listener error: {exc}")
