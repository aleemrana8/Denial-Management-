"""Celery worker for async task processing — RabbitMQ broker."""
from celery import Celery
from app.core.config import settings

celery_app = Celery(
    "denial_management",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.REDIS_URL,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    broker_connection_retry_on_startup=True,
    task_routes={
        "app.tasks.predict_claim": {"queue": "predictions"},
        "app.tasks.batch_predict": {"queue": "predictions"},
        "app.tasks.generate_recommendation": {"queue": "gpt"},
        "app.tasks.retrain_models": {"queue": "training"},
        "app.tasks.validate_batch": {"queue": "validation"},
        "app.tasks.export_report": {"queue": "reports"},
    },
)


@celery_app.task(name="app.tasks.predict_claim", bind=True, max_retries=3)
def predict_claim_task(self, claim_data: dict):
    """Async single claim prediction."""
    try:
        from app.services.data_pipeline import data_cleaner, feature_engineer
        from app.ml.inference import predictor

        df = data_cleaner.clean([claim_data])
        df = feature_engineer.transform(df)
        features = feature_engineer.get_feature_vector(df)
        result = predictor.predict(features[0])
        return {"claim_id": claim_data.get("claim_id"), **result}
    except Exception as exc:
        self.retry(exc=exc, countdown=2 ** self.request.retries)


@celery_app.task(name="app.tasks.batch_predict", bind=True, max_retries=2)
def batch_predict_task(self, claims_data: list):
    """Async batch prediction."""
    try:
        from app.services.data_pipeline import data_cleaner, feature_engineer
        from app.ml.inference import predictor

        df = data_cleaner.clean(claims_data)
        df = feature_engineer.transform(df)
        features = feature_engineer.get_feature_vector(df)
        results = predictor.predict_batch(features)
        return results
    except Exception as exc:
        self.retry(exc=exc, countdown=5)


@celery_app.task(name="app.tasks.validate_batch", bind=True, max_retries=1)
def validate_batch_task(self, claims_data: list):
    """Async batch validation."""
    try:
        from app.services.validation_engine import validation_engine
        results = validation_engine.validate_batch(claims_data)
        return [r.to_dict() for r in results]
    except Exception as exc:
        self.retry(exc=exc, countdown=3)


@celery_app.task(name="app.tasks.retrain_models", bind=True, max_retries=1)
def retrain_models_task(self, model_type: str = "parent"):
    """Async model retraining task."""
    try:
        from app.ml.ensemble_training import ensemble_trainer
        from app.ml.mlops import experiment_tracker
        import numpy as np

        # In production, training data would come from the database
        logger_msg = f"Retraining {model_type} model — triggered by Celery task"
        return {"status": "retraining_queued", "model_type": model_type, "message": logger_msg}
    except Exception as exc:
        self.retry(exc=exc, countdown=30)
