from collections import deque
import numpy as np

MIN_SAMPLES = 90


class MultiRPPGBuffer:
    def __init__(self, max_seconds=6):
        self.max_seconds = max_seconds
        self.timestamps = deque()
        self.roi_values = {
            "forehead": deque(),
            "left": deque(),
            "right": deque(),
        }

    def add(self, roi_rgb, timestamp_sec):
        self.timestamps.append(float(timestamp_sec))

        for name in self.roi_values:
            self.roi_values[name].append(roi_rgb[name])

        while self.timestamps and (self.timestamps[-1] - self.timestamps[0] > self.max_seconds):
            self.timestamps.popleft()
            for name in self.roi_values:
                self.roi_values[name].popleft()

    def ready(self, min_samples=MIN_SAMPLES):
        return len(self.timestamps) >= min_samples

    def get_arrays(self):
        if len(self.timestamps) == 0:
            return None, None

        t = np.array(self.timestamps, dtype=float)
        t = t - t[0]

        roi_arrays = {}
        for name in self.roi_values:
            roi_arrays[name] = np.array(self.roi_values[name], dtype=float)

        return t, roi_arrays