import logging

import cv2
import numpy as np
from ultralytics import YOLO

logger = logging.getLogger(__name__)

# Classe COCO corrispondente a "person"
_PERSON_CLASS_ID = 0


class YoloDetector:
    """
    Wrapper attorno a YOLOv8 per la detection di persone.
    Restituisce bounding box e crop delle persone rilevate.
    """

    def __init__(self, model_path: str, confidence: float = 0.4) -> None:
        logger.info("Caricamento modello YOLO: %s", model_path)
        self._model = YOLO(model_path)
        self._confidence = confidence
        logger.info("Modello YOLO pronto")

    def detect(self, image: np.ndarray) -> list[tuple[tuple[int, int, int, int], float, np.ndarray]]:
        """
        Esegue la detection su un'immagine BGR.

        Restituisce una lista di (bbox, confidence, crop) dove:
        - bbox: (x1, y1, x2, y2) in pixel
        - confidence: score YOLO (0-1)
        - crop: ritaglio della persona (BGR numpy array)
        """
        results = self._model(
            image,
            classes=[_PERSON_CLASS_ID],
            conf=self._confidence,
            verbose=False,
        )

        detections = []
        boxes = results[0].boxes

        if boxes is None or len(boxes) == 0:
            return detections

        for box in boxes:
            x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
            conf = float(box.conf[0])

            # Assicura che il crop sia dentro i bordi dell'immagine
            h, w = image.shape[:2]
            x1, y1 = max(0, x1), max(0, y1)
            x2, y2 = min(w, x2), min(h, y2)

            if x2 <= x1 or y2 <= y1:
                continue

            crop = image[y1:y2, x1:x2].copy()
            detections.append(((x1, y1, x2, y2), conf, crop))

        return detections

    @staticmethod
    def decode_image(image_bytes: bytes) -> np.ndarray | None:
        """Decodifica bytes JPEG/PNG in un array BGR numpy."""
        arr = np.frombuffer(image_bytes, dtype=np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        return img
