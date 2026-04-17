import os
os.environ["MEDIAPIPE_DISABLE_GPU"] = "1"

import cv2
import numpy as np
import mediapipe as mp

mp_face_mesh = mp.solutions.face_mesh


class FaceROIExtractor:
    def __init__(self):
        self.mesh = mp_face_mesh.FaceMesh(
            static_image_mode=False,
            max_num_faces=1,
            refine_landmarks=False,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
        )

        self.forehead_idx = [10, 67, 69, 104, 108]
        self.left_cheek_idx = [50, 101, 118, 119, 120]
        self.right_cheek_idx = [280, 330, 347, 348, 349]

    def _landmarks_to_points(self, landmarks, w, h, indices):
        pts = []
        for idx in indices:
            lm = landmarks[idx]
            pts.append((int(lm.x * w), int(lm.y * h)))
        return np.array(pts, dtype=np.int32)

    def _mean_rgb_from_polygon(self, frame, polygon):
        mask = np.zeros(frame.shape[:2], dtype=np.uint8)
        cv2.fillPoly(mask, [polygon], 255)
        roi = cv2.bitwise_and(frame, frame, mask=mask)

        pixels = roi[mask == 255]
        if len(pixels) == 0:
            return None

        mean_bgr = pixels.mean(axis=0)
        mean_rgb = mean_bgr[::-1]
        return mean_rgb

    def extract_roi_signals(self, frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        result = self.mesh.process(rgb)

        if not result.multi_face_landmarks:
            return None, None

        face_landmarks = result.multi_face_landmarks[0].landmark
        h, w = frame.shape[:2]

        forehead = self._landmarks_to_points(face_landmarks, w, h, self.forehead_idx)
        left_cheek = self._landmarks_to_points(face_landmarks, w, h, self.left_cheek_idx)
        right_cheek = self._landmarks_to_points(face_landmarks, w, h, self.right_cheek_idx)

        forehead_rgb = self._mean_rgb_from_polygon(frame, forehead)
        left_rgb = self._mean_rgb_from_polygon(frame, left_cheek)
        right_rgb = self._mean_rgb_from_polygon(frame, right_cheek)

        if forehead_rgb is None or left_rgb is None or right_rgb is None:
            return None, None

        combined_rgb = (forehead_rgb + left_rgb + right_rgb) / 3.0

        polygons = {
            "forehead": forehead,
            "left_cheek": left_cheek,
            "right_cheek": right_cheek,
        }

        return combined_rgb, polygons