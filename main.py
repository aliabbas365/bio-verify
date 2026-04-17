import cv2
import sys
import os
import json

# allow importing the analyzer from the outputs folder
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "outputs"))

from config import MODE, SETTINGS
from face_pipeline_gpu import FaceROIExtractorGPU
from rppg_extractor import MultiRPPGBuffer
from signal_analyzer import analyze_multi_roi
from decision_engine import classify_multi_roi, DecisionSmoother


PROCESS_W = 640
PROCESS_H = 360
FRAME_SKIP = 2
ANALYZE_EVERY = 5


def draw_polygons(frame, polygons):
    if polygons is None:
        return frame
    for poly in polygons.values():
        cv2.polylines(frame, [poly], True, (0, 255, 0), 1)
    return frame


def open_source():
    if len(sys.argv) > 1:
        source = sys.argv[1]
        cap = cv2.VideoCapture(source)
        if not cap.isOpened():
            raise RuntimeError(f"Could not open video source: {source}")
        print(f"[INFO] Using video source: {source}")
        return cap, source

    raise RuntimeError("Please provide a video path, e.g. python3 main.py samples/my_video.mp4")


def make_writer(output_path, width=960, height=540, fps=25.0):
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    if not writer.isOpened():
        raise RuntimeError(f"Could not open video writer: {output_path}")
    return writer


def main():
    cap, source = open_source()
    cfg = SETTINGS[MODE]
    extractor = FaceROIExtractorGPU("models/face_landmarker.task")
    buffer = MultiRPPGBuffer(max_seconds=cfg["buffer_seconds"])
    smoother = DecisionSmoother(maxlen=cfg["smoother_len"])

    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps is None or fps <= 1:
        fps = 25.0

    os.makedirs("outputs", exist_ok=True)
    output_path = "outputs/annotated_output.mp4"
    summary_path = "outputs/summary.json"
    writer = make_writer(output_path, 960, 540, fps)

    print(f"[INFO] Writing output to: {output_path}")

    frame_count = 0
    last_logged_second = -1

    last_results = None
    last_status = "AI"
    last_reason = ""
    last_consensus_bpm = None
    last_confidence = 0.0

    summary_records = []

    while True:
        ret, frame_full = cap.read()
        if not ret:
            break

        frame_count += 1

        display_frame = cv2.resize(frame_full, (960, 540))
        frame = cv2.resize(frame_full, (PROCESS_W, PROCESS_H))

        polygons = None

        if frame_count % FRAME_SKIP == 0:
            timestamp_ms = int((frame_count / fps) * 1000)
            roi_rgb, polygons = extractor.extract_roi_signals(frame, timestamp_ms)

            if roi_rgb is not None:
                timestamp_sec = frame_count / fps
                buffer.add(roi_rgb, timestamp_sec)

            if buffer.ready() and frame_count % ANALYZE_EVERY == 0:
                t, roi_arrays = buffer.get_arrays()
                last_results = analyze_multi_roi(t, roi_arrays)

                decision = classify_multi_roi(
                    last_results,
                    min_quality=0.12 if MODE == "production" else 0.16,
                    bpm_tolerance=10.0 if MODE == "production" else 8.0,
                )

                raw_status = decision["decision"]
                last_reason = decision["reason"]
                last_consensus_bpm = decision["consensus_bpm"]
                last_confidence = float(decision["confidence"])

                smoother.update(raw_status)
                last_status = smoother.smoothed_label()

                current_second = int(frame_count / fps)

                record = {
                    "time_sec": current_second,
                    "raw_status": raw_status,
                    "smoothed_status": last_status,
                    "reason": last_reason,
                    "confidence": round(last_confidence, 4),
                    "consensus_bpm": last_consensus_bpm,
                    "rois": {},
                }

                if last_results is not None:
                    for name, result in last_results.items():
                        if result is not None:
                            record["rois"][name] = {
                                "bpm": round(result["bpm"], 2),
                                "quality": round(result["quality"], 3),
                            }

                summary_records.append(record)

                if current_second != last_logged_second:
                    last_logged_second = current_second
                    print(
                        f"[INFO] t={current_second}s | "
                        f"Raw={raw_status} | Smoothed={last_status} | "
                        f"Reason={last_reason} | Consensus BPM={last_consensus_bpm}"
                    )

                    if last_results is not None:
                        for name, result in last_results.items():
                            if result is not None:
                                print(
                                    f"    {name}: BPM={result['bpm']:.1f} | Q={result['quality']:.2f}"
                                )

        if polygons is not None:
            scaled_polygons = {}
            sx = 960 / PROCESS_W
            sy = 540 / PROCESS_H
            for name, poly in polygons.items():
                poly_scaled = poly.astype(float)
                poly_scaled[:, 0] *= sx
                poly_scaled[:, 1] *= sy
                scaled_polygons[name] = poly_scaled.astype(int)
            display_frame = draw_polygons(display_frame, scaled_polygons)

        decision_color = (0, 255, 0) if last_status == "Real" else (0, 0, 255)

        cv2.putText(
            display_frame,
            f"Decision: {last_status}",
            (20, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            decision_color,
            2,
        )
        cv2.putText(
            display_frame,
            f"Reason: {last_reason}",
            (20, 65),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 255),
            2,
        )

        if last_consensus_bpm is not None:
            cv2.putText(
                display_frame,
                f"Consensus BPM: {last_consensus_bpm:.1f}",
                (20, 100),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 255),
                2,
            )

        cv2.putText(
            display_frame,
            f"Conf: {last_confidence:.2f}",
            (20, 135),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 255, 255),
            2,
        )

        if last_results is not None:
            y = 175
            for name in ["forehead", "left", "right"]:
                result = last_results.get(name)
                if result is not None:
                    text = f"{name}: BPM={result['bpm']:.1f} Q={result['quality']:.2f}"
                else:
                    text = f"{name}: no signal"
                cv2.putText(
                    display_frame,
                    text,
                    (20, y),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (255, 255, 255),
                    2,
                )
                y += 30

        writer.write(display_frame)

    cap.release()
    writer.release()

    real_count = sum(1 for r in summary_records if r["smoothed_status"] == "Real")
    ai_count = sum(1 for r in summary_records if r["smoothed_status"] == "AI")
    total = max(real_count + ai_count, 1)

    real_ratio = real_count / total
    avg_confidence = (
        sum(r.get("confidence", 0.0) for r in summary_records) / len(summary_records)
        if summary_records else 0.0
    )

    confidence_score = round((0.55 * real_ratio + 0.45 * avg_confidence) * 100, 1)
    overall = "Real" if confidence_score >= 35 else "AI"

    summary = {
        "mode": MODE,
        "source": source,
        "overall_decision": overall,
        "confidence_score": confidence_score,
        "real_ratio": real_ratio,
        "average_confidence": avg_confidence,
        "total_records": len(summary_records),
        "real_count": real_count,
        "ai_count": ai_count,
        "records": summary_records,
    }

    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=2)

    print("[INFO] Processing complete.")
    print(f"[INFO] Saved annotated video to: {output_path}")
    print(f"[INFO] Saved summary to: {summary_path}")
    print(f"[INFO] Confidence score: {confidence_score}")
    print(f"[INFO] Overall decision: {overall}")


if __name__ == "__main__":
    main()