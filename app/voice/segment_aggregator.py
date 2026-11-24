
import queue
import threading
import time

import numpy as np


class SegmentAggregator:
    """
    Combines adjacent VAD speech segments into larger utterances.

    Flushes accumulated audio when:
      1. No new segment arrives for merge_gap seconds.
      2. Maximum utterance duration is reached.
      3. The aggregator is stopped.
    """

    SAMPLE_RATE = 16000

    def __init__(
        self,
        on_utterance,
        merge_gap=1.2,
        max_duration=20.0,
    ):
        self.on_utterance = on_utterance
        self.merge_gap = merge_gap
        self.max_samples = int(max_duration * self.SAMPLE_RATE)

        self.input_queue = queue.Queue(maxsize=30)
        self.stop_event = threading.Event()
        self.thread = None

        self.dropped_segments = 0
        self.utterance_count = 0

    def start(self):
        if self.thread and self.thread.is_alive():
            return

        self.stop_event.clear()
        self.thread = threading.Thread(
            target=self._run,
            name="ICEROAST-Aggregator",
            daemon=True,
        )
        self.thread.start()

    def submit(self, audio):
        """Submit one VAD segment without blocking the VAD thread."""

        if self.stop_event.is_set():
            return False

        audio = np.asarray(audio, dtype=np.int16).copy()

        if audio.size == 0:
            return False

        try:
            self.input_queue.put_nowait(audio)
            return True
        except queue.Full:
            self.dropped_segments += 1
            print("[Aggregator] Input queue full. Segment dropped.")
            return False

    def _deliver(self, chunks):
        if not chunks:
            return

        audio = np.concatenate(chunks)

        if audio.size == 0:
            return

        self.utterance_count += 1
        duration = len(audio) / self.SAMPLE_RATE

        print(
            f"[Aggregator] Utterance {self.utterance_count}: "
            f"{duration:.2f}s"
        )

        try:
            self.on_utterance(audio)
        except Exception as exc:
            print(f"[Aggregator] Delivery error: {exc}")

    def _run(self):
        chunks = []
        total_samples = 0
        last_segment_time = None

        while True:
            timeout = None

            if chunks and last_segment_time is not None:
                remaining = (
                    self.merge_gap
                    - (time.monotonic() - last_segment_time)
                )
                timeout = max(0.0, remaining)

            try:
                audio = self.input_queue.get(timeout=timeout)
                self.input_queue.task_done()

                if audio is None:
                    break

                # Flush first if this segment would exceed the limit.
                if chunks and total_samples + len(audio) > self.max_samples:
                    self._deliver(chunks)
                    chunks = []
                    total_samples = 0

                chunks.append(audio)
                total_samples += len(audio)
                last_segment_time = time.monotonic()

                # Flush immediately if the limit is reached.
                if total_samples >= self.max_samples:
                    self._deliver(chunks)
                    chunks = []
                    total_samples = 0
                    last_segment_time = None

            except queue.Empty:
                if chunks:
                    self._deliver(chunks)

                chunks = []
                total_samples = 0
                last_segment_time = None

        # Flush any remaining audio during shutdown.
        if chunks:
            self._deliver(chunks)

    def stop(self, timeout=5):
        self.stop_event.set()

        # Signal the worker to flush and exit.
        self.input_queue.put(None)

        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=timeout)
