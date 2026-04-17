class TemporalAnalyzer:
    def __init__(self, stable_min_conf=0.10, mode="production"):
        self.stable_min_conf = stable_min_conf
        self.mode = mode
        self.records = []

    def add_record(self, record):
        self.records.append(record)

    def _build_segments(self):
        if not self.records:
            return []

        segments = []
        start_idx = 0
        current_label = self.records[0]["smoothed_status"]

        for i in range(1, len(self.records)):
            label = self.records[i]["smoothed_status"]
            if label != current_label:
                segments.append({
                    "label": current_label,
                    "start_time": self.records[start_idx]["time_sec"],
                    "end_time": self.records[i - 1]["time_sec"],
                    "length": self.records[i - 1]["time_sec"] - self.records[start_idx]["time_sec"] + 1,
                    "records": self.records[start_idx:i],
                })
                start_idx = i
                current_label = label

        segments.append({
            "label": current_label,
            "start_time": self.records[start_idx]["time_sec"],
            "end_time": self.records[-1]["time_sec"],
            "length": self.records[-1]["time_sec"] - self.records[start_idx]["time_sec"] + 1,
            "records": self.records[start_idx:],
        })

        return segments

    def summarize(self):
        if not self.records:
            return {
                "longest_real_segment_sec": 0,
                "longest_suspicious_segment_sec": 0,
                "dropout_ratio": 1.0,
                "stable_ratio": 0.0,
                "uncertain_ratio": 0.0,
                "suspicious_ratio": 1.0,
                "consistency_score": -1.0,
                "decision_confidence": "Low",
                "signal_stability": "Weak",
                "segments": [],
                "overall_temporal_decision": "Inconclusive",
            }

        segments = self._build_segments()

        longest_real = 0
        longest_susp = 0

        stable_count = 0.0
        uncertain_count = 0.0
        suspicious_count = 0.0

        for r in self.records:
            conf = r.get("confidence", 0.0)
            reason = r.get("reason", "")
            label = r.get("smoothed_status", "Suspicious")

            # Strong authentic evidence
            if label == "Likely Real" and conf >= 0.10:
                stable_count += 1.0

            # Weak evidence / measurement failure -> uncertainty, not fake
            elif reason in ["INSUFFICIENT_ROIS", "LOW_CONFIDENCE"]:
                uncertain_count += 1.0

            # ROI incoherence is more suspicious than just weak signal
            elif reason == "INCONSISTENT_ROIS":
                suspicious_count += 1.0

            else:
                uncertain_count += 1.0

        for seg in segments:
            if seg["label"] == "Likely Real":
                longest_real = max(longest_real, seg["length"])
            else:
                longest_susp = max(longest_susp, seg["length"])

        total = max(stable_count + uncertain_count + suspicious_count, 1.0)

        stable_ratio = stable_count / total
        uncertain_ratio = uncertain_count / total
        suspicious_ratio = suspicious_count / total

        # Keep old dropout notion for compatibility in UI
        dropout_ratio = (uncertain_count + suspicious_count) / total
        consistency_score = stable_ratio - suspicious_ratio

        avg_conf = sum(r.get("confidence", 0.0) for r in self.records) / len(self.records)

        real_evidence = (
            0.30 * stable_ratio +
            0.25 * avg_conf +
            0.20 * min(longest_real / 10.0, 1.0) +
            0.15 * (1.0 - suspicious_ratio) +
            0.10 * max(consistency_score, 0.0)
        )

        confidence_score = round(real_evidence * 100, 1)

        if confidence_score >= 60:
            label = "Real"
        else:
            label = "AI"

        overall = label

        if avg_conf >= 0.18:
            decision_confidence = "High"
        elif avg_conf >= 0.10:
            decision_confidence = "Medium"
        else:
            decision_confidence = "Low"

        if stable_ratio >= 0.45:
            signal_stability = "Strong"
        elif stable_ratio >= 0.20:
            signal_stability = "Moderate"
        else:
            signal_stability = "Weak"

        compact_segments = []
        for seg in segments:
            seg_avg_conf = 0.0
            if seg["records"]:
                seg_avg_conf = sum(r.get("confidence", 0.0) for r in seg["records"]) / len(seg["records"])

            compact_segments.append({
                "label": seg["label"],
                "start_time": seg["start_time"],
                "end_time": seg["end_time"],
                "length_sec": seg["length"],
                "avg_confidence": round(seg_avg_conf, 4),
            })

        return {
            "longest_real_segment_sec": longest_real,
            "longest_suspicious_segment_sec": longest_susp,
            "dropout_ratio": round(dropout_ratio, 4),
            "stable_ratio": round(stable_ratio, 4),
            "uncertain_ratio": round(uncertain_ratio, 4),
            "suspicious_ratio": round(suspicious_ratio, 4),
            "consistency_score": round(consistency_score, 4),
            "confidence_score": confidence_score,
            "decision_confidence": decision_confidence,
            "signal_stability": signal_stability,
            "segments": compact_segments,
            "overall_temporal_decision": overall,
        }