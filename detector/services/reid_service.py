import logging
from pathlib import Path

import numpy as np
import torch

logger = logging.getLogger(__name__)


class ReidService:
    """
    Estrae embedding ReID da crop di persone usando boxmot (OSNet).
    Gli embedding vengono usati per identificare la stessa persona
    attraverso frame diversi e telecamere diverse.

    Modelli disponibili (si scaricano automaticamente):
    - osnet_x0_25_msmt17.pt  — leggero, ottimo per CPU
    - osnet_x1_0_msmt17.pt   — più accurato, più lento
    """

    def __init__(self, model_name: str, device: str = "cpu") -> None:
        from boxmot.appearance.reid_auto_backend import ReidAutoBackend

        logger.info("Caricamento modello ReID: %s su %s", model_name, device)

        self._device = torch.device(device)
        self._model = ReidAutoBackend(
            weights=Path(model_name),
            device=self._device,
            half=False,
        )
        logger.info("Modello ReID pronto")

    def extract(self, crops: list[np.ndarray]) -> np.ndarray:
        """
        Estrae embedding da una lista di crop BGR.

        Ritorna un array numpy di forma (N, D) dove D è la dimensione
        dell'embedding (tipicamente 512 per OSNet).
        Array vuoto se crops è vuoto.
        """
        if not crops:
            return np.empty((0, 512), dtype=np.float32)

        # boxmot si aspetta crop BGR in formato numpy
        features = self._model.get_features(crops)

        # Normalizza L2 gli embedding per usare cosine similarity
        norms = np.linalg.norm(features, axis=1, keepdims=True)
        norms = np.where(norms == 0, 1, norms)  # evita divisione per zero
        return (features / norms).astype(np.float32)
