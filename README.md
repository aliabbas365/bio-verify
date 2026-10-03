# Bio-Verify: Contactless Deepfake & Liveness Detection

[![Python](https://img.shields.io/badge/Python-3.9%2B-blue.svg)](https://www.python.org/)
[![OpenCV](https://img.shields.io/badge/OpenCV-4.x-green.svg)](https://opencv.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-App-red.svg)](https://streamlit.io/)

**Bio-Verify** is a contactless deepfake and liveness detection tool designed to combat synthetic media spoofing in video streams. By extracting subtle Remote Photoplethysmography (rPPG) blood-volume pulse signals and skin-tone variations using computer vision and signal processing, the system distinguishes real human biological subjects from pre-recorded videos and deepfakes.

---

## 🚀 Key Features
* **Contactless rPPG Extraction:** Captures microscopic color shifts in facial skin caused by blood flow to measure live biological pulses.
* **Fast Fourier Transform (FFT) Analysis:** Converts temporal color signals into the frequency domain to identify authentic heart rate peaks.
* **Deepfake & Spoof Mitigation:** Flags static video replays and digital injection attacks that lack valid biological signals.
* **Interactive Dashboard:** Built with Streamlit for real-time video processing and live confidence telemetry visualization.

---

## 🛠️ Technical Architecture
1. **Face Detection & Tracking:** Detects face regions of interest (ROI) frame-by-frame using `OpenCV`.
2. **Signal Extraction:** Isolates the green color channel from facial skin patches over a temporal sliding window.
3. **Filtering & FFT:** Applies signal detrending, bandpass filtering (via `SciPy`), and Fast Fourier Transform analysis to expose heartbeat frequencies.
4. **Decision Engine:** Evaluates signal strength and periodicity against biological thresholds to classify the feed as genuine or spoofed.

---

## 📦 Tech Stack
* **Language:** Python
* **Computer Vision:** OpenCV, NumPy
* **Signal Processing & Math:** SciPy (FFT, filtering)
* **Frontend UI:** Streamlit

---

## ⚙️ Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/aliabbas365/bio-verify.git](https://github.com/aliabbas365/bio-verify.git)
   cd bio-verify
