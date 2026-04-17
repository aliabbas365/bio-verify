from collections import deque


class DecisionSmoother:
    def __init__(self, maxlen=8):
        self.labels = deque(maxlen=maxlen)

    def update(self, label):
        self.labels.append(label)

    def smoothed_label(self):
        if not self.labels:
            return "AI"

        real_count = sum(1 for x in self.labels if x == "Real")
        ai_count = sum(1 for x in self.labels if x == "AI")

        return "Real" if real_count >= ai_count else "AI"


def roi_is_valid(result, min_quality=0.12):
    if result is None:
        return False

    bpm = result["bpm"]
    q = result["quality"]
    return 50 <= bpm <= 120 and q >= min_quality


def compute_confidence(avg_q, bpm_gap):
    # quality contribution (0.10–0.25 range maps roughly to 0–1)
    q_score = min(1.0, max(0.0, (avg_q - 0.10) / 0.15))

    # agreement contribution: smaller bpm gap = better
    gap_score = max(0.0, 1.0 - (bpm_gap / 20.0))

    return 0.6 * q_score + 0.4 * gap_score


def classify_multi_roi(results, min_quality=0.12, bpm_tolerance=10.0):
    left = results.get("left")
    right = results.get("right")

    left_ok = roi_is_valid(left, min_quality)
    right_ok = roi_is_valid(right, min_quality)

    if left_ok and right_ok:
        bpm_gap = abs(left["bpm"] - right["bpm"])
        avg_q = (left["quality"] + right["quality"]) / 2.0

        if bpm_gap <= bpm_tolerance:
            confidence = compute_confidence(avg_q, bpm_gap)
            return {
                "decision": "Real",
                "reason": "CHEEK_CONSENSUS",
                "confidence": float(confidence),
                "consensus_bpm": float((left["bpm"] + right["bpm"]) / 2.0),
            }

        if bpm_gap >= 25 and avg_q >= 0.18:
            return {
                "decision": "AI",
                "reason": "STRONG_CHEEK_CONTRADICTION",
                "confidence": 0.75,
                "consensus_bpm": None,
            }

        return {
            "decision": "Real",
            "reason": "CHEEK_MISMATCH_WEAK_REAL",
            "confidence": 0.20,
            "consensus_bpm": None,
        }

    if left_ok or right_ok:
        cheek = left if left_ok else right
        cheek_q = cheek["quality"]

        confidence = min(0.25, max(0.05, (cheek_q - 0.10) / 0.20))
        return {
            "decision": "Real",
            "reason": "SINGLE_CHEEK_SIGNAL",
            "confidence": float(confidence),
            "consensus_bpm": float(cheek["bpm"]),
        }

    return {
        "decision": "Real",
        "reason": "NO_RELIABLE_CHEEK_SIGNAL",
        "confidence": 0.05,
        "consensus_bpm": None,
    }