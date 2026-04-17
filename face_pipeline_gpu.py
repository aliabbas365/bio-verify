import cv2
import numpy as np
import mediapipe as mp

from mediapipe.tasks.python import vision


class FaceROIExtractorGPU:
    def __init__(self, model_path):
        BaseOptions = mp.tasks.BaseOptions
        FaceLandmarker = vision.FaceLandmarker
        FaceLandmarkerOptions = vision.FaceLandmarkerOptions
        VisionRunningMode = vision.RunningMode

        options = FaceLandmarkerOptions(
            base_options=BaseOptions(
                model_asset_path=model_path,
                delegate=BaseOptions.Delegate.GPU,
            ),
            running_mode=VisionRunningMode.VIDEO,
            num_faces=1,
        )

        self.landmarker = FaceLandmarker.create_from_options(options)

        self.forehead_idx = [10, 67, 69, 104, 108, 109, 151, 337, 338, 297, 299]
        self.left_cheek_idx = [50, 101, 118, 119, 120, 121, 205, 187, 147, 123]
        self.right_cheek_idx = [280, 330, 347, 348, 349, 350, 425, 411, 376, 352]

    def _landmarks_to_points(self, landmarks, w, h, indices):
        pts = []
        for idx in indices:
            lm = landmarks[idx]
            pts.append((int(lm.x * w), int(lm.y * h)))
        return np.array(pts, dtype=np.int32)

    def _mean_rgb(self, frame, polygon):
        mask = np.zeros(frame.shape[:2], dtype=np.uint8)
        cv2.fillPoly(mask, [polygon], 255)
        pixels = frame[mask == 255]
        if len(pixels) == 0:
            return None
        return pixels.mean(axis=0)[::-1]  # RGB

    def extract_roi_signals(self, frame, timestamp_ms):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

        result = self.landmarker.detect_for_video(mp_image, timestamp_ms)

        if not result.face_landmarks:
            return None, None

        landmarks = result.face_landmarks[0]
        h, w = frame.shape[:2]

        forehead = self._landmarks_to_points(landmarks, w, h, self.forehead_idx)
        left = self._landmarks_to_points(landmarks, w, h, self.left_cheek_idx)
        right = self._landmarks_to_points(landmarks, w, h, self.right_cheek_idx)

        f_rgb = self._mean_rgb(frame, forehead)
        l_rgb = self._mean_rgb(frame, left)
        r_rgb = self._mean_rgb(frame, right)

        if f_rgb is None or l_rgb is None or r_rgb is None:
            return None, None

        roi_rgb = {
            "forehead": f_rgb,
            "left": l_rgb,
            "right": r_rgb,
        }

        polygons = {
            "forehead": forehead,
            "left": left,
            "right": right,
        }

        return roi_rgb, polygons