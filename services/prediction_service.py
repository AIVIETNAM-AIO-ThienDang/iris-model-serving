import time

from core.logger import logger  # NEW
from models.iris_model import IrisModel
from schemas.prediction import IrisFeatures
from services.errors import LowConfidenceError, ModelNotFoundError


class PredictionService:
    def __init__(self, model: IrisModel):
        self._model = model

    def predict(
        self,
        payload: IrisFeatures,
        min_confidence: float = 0.0
    ) -> dict:

        features = payload.to_vector()

        start_time = time.perf_counter()

        raw = self._model.predict(features)

        end_time = time.perf_counter()

        inference_time_ms = round(
            (end_time - start_time) * 1000, 4
        )

        scores: dict[str, float] = raw["scores"]
        best_label = max(scores, key=scores.get)
        confidence = scores[best_label]

        if confidence < min_confidence:

            logger.warning(
                "Low confidence=%.4f | Threshold=%.4f | Time=%.4fms",
                confidence,
                min_confidence,
                inference_time_ms
            )

            raise LowConfidenceError(
                confidence, min_confidence
            )

        # NEW: Ghi log dự đoán thành công
        logger.info(
            "Prediction=%s | Confidence=%.4f | Time=%.4fms",
            raw["class_name"],
            confidence,
            inference_time_ms
        )

        return {
            "model": self._model.name,
            "predicted_label": raw["class_name"],
            "predicted_class": raw["class_index"],
            "confidence": round(confidence, 4),
            "inference_time_ms": inference_time_ms,
            "probabilities": [
                {
                    "label": label,
                    "probability": round(score, 4)
                }
                for label, score in scores.items()
            ],
            "debug_raw_scores": raw["raw_scores"],
        }

    def get_model(self, model_id: str) -> dict:

        if model_id != self._model.name:
            raise ModelNotFoundError(model_id)

        return {
            "id": self._model.name,
            "algorithm": self._model.algorithm,
            "dataset": self._model.dataset,
            "classes": self._model.target_names,
        }

    def check_readiness(self) -> dict:

        is_ready = self._model.is_loaded

        return {
            "status": "ready" if is_ready else "not_ready",
            "model_loaded": is_ready,
            "model_name": self._model.name
        }