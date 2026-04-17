import numpy as np
from scipy.signal import butter, filtfilt, detrend


def estimate_fps(timestamps):
    if len(timestamps) < 2:
        return None
    diffs = np.diff(timestamps)
    mean_dt = np.mean(diffs)
    if mean_dt <= 0:
        return None
    return 1.0 / mean_dt


def bandpass_filter(signal, fs, low=0.8, high=3.0, order=3):
    nyq = 0.5 * fs
    lowc = low / nyq
    highc = high / nyq
    if highc >= 1.0:
        highc = 0.99
    b, a = butter(order, [lowc, highc], btype="band")
    return filtfilt(b, a, signal)


def pos_method(rgb):
    eps = 1e-8
    rgb = np.asarray(rgb, dtype=np.float64)

    mean_rgb = np.mean(rgb, axis=0) + eps
    normalized = rgb / mean_rgb

    xs = 3 * normalized[:, 0] - 2 * normalized[:, 1]
    ys = 1.5 * normalized[:, 0] + normalized[:, 1] - 1.5 * normalized[:, 2]

    alpha = (np.std(xs) + eps) / (np.std(ys) + eps)
    s = xs - alpha * ys
    return s


def analyze_single_roi(t, rgb):
    if len(t) < 64:
        return None

    fs = estimate_fps(t)
    if fs is None or fs < 10:
        return None

    signal = pos_method(rgb)
    signal = detrend(signal)
    signal = (signal - np.mean(signal)) / (np.std(signal) + 1e-8)

    try:
        filtered = bandpass_filter(signal, fs)
    except Exception:
        return None

    n = len(filtered)
    freqs = np.fft.rfftfreq(n, d=1.0 / fs)
    fft_vals = np.abs(np.fft.rfft(filtered))

    valid = (freqs >= 0.8) & (freqs <= 3.0)
    if not np.any(valid):
        return None

    valid_freqs = freqs[valid]
    valid_fft = fft_vals[valid]

    peak_idx = np.argmax(valid_fft)
    peak_freq = valid_freqs[peak_idx]
    bpm = peak_freq * 60.0

    peak_power = valid_fft[peak_idx]
    total_power = np.sum(valid_fft) + 1e-8
    quality = float(peak_power / total_power)

    return {
        "fs": fs,
        "bpm": float(bpm),
        "peak_freq": float(peak_freq),
        "quality": quality,
    }


def analyze_multi_roi(t, roi_arrays):
    results = {}
    for name, rgb in roi_arrays.items():
        results[name] = analyze_single_roi(t, rgb)
    return results