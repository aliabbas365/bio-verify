MODE = "production"


SETTINGS = {
    "production": {
        "min_quality": 0.16,
        "bpm_tolerance": 12.0,
        "smoother_len": 12,
        "buffer_seconds": 6,
        "min_agreeing_rois": 2,
        "final_real_ratio": 0.50,
    },
    "forensic": {
        "min_quality": 0.18,
        "bpm_tolerance": 8.0,
        "smoother_len": 12,
        "buffer_seconds": 8,
        "min_agreeing_rois": 2,
        "final_real_ratio": 0.70,
    }
}
