"""Application configuration with HIPAA-compliant defaults."""
from typing import List
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    # Application
    PROJECT_NAME: str = "Healthcare Denial Management Platform"
    VERSION: str = "1.0.0"
    API_V1_PREFIX: str = "/api/v1"
    DEBUG: bool = False

    # Security
    SECRET_KEY: str = Field(..., env="SECRET_KEY")
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:3000"]
    ALLOWED_HOSTS: List[str] = ["*"]

    # Database - SQL Server
    DB_HOST: str = Field("localhost", env="DB_HOST")
    DB_PORT: int = Field(1433, env="DB_PORT")
    DB_NAME: str = Field("denial_management", env="DB_NAME")
    DB_USER: str = Field("sa", env="DB_USER")
    DB_PASSWORD: str = Field(..., env="DB_PASSWORD")
    DB_DRIVER: str = "ODBC+Driver+18+for+SQL+Server"
    DATABASE_URL: str = ""

    # Redis
    REDIS_HOST: str = Field("localhost", env="REDIS_HOST")
    REDIS_PORT: int = Field(6379, env="REDIS_PORT")
    REDIS_URL: str = ""

    # OpenAI / GPT-4
    OPENAI_API_KEY: str = Field("", env="OPENAI_API_KEY")
    GPT_MODEL: str = "gpt-4"
    GPT_MAX_TOKENS: int = 1500
    GPT_TEMPERATURE: float = 0.3

    # ML Models
    MODEL_DIR: str = "app/ml/saved_models"
    PARENT_MODEL_PATH: str = "app/ml/saved_models/parent_model.cbm"
    CHILD_MODEL_PATH: str = "app/ml/saved_models/child_model.cbm"
    SUBCHILD_MODEL_PATH: str = "app/ml/saved_models/subchild_model.cbm"
    CONFIDENCE_THRESHOLD: float = 0.7

    # Celery
    CELERY_BROKER_URL: str = ""

    # RabbitMQ
    RABBITMQ_HOST: str = Field("localhost", env="RABBITMQ_HOST")
    RABBITMQ_PORT: int = Field(5672, env="RABBITMQ_PORT")
    RABBITMQ_USER: str = Field("guest", env="RABBITMQ_USER")
    RABBITMQ_PASSWORD: str = Field("guest", env="RABBITMQ_PASSWORD")
    RABBITMQ_URL: str = ""

    # Rate Limiting
    RATE_LIMIT_DEFAULT: str = "100/minute"
    RATE_LIMIT_PREDICTIONS: str = "30/minute"

    # Retraining
    RETRAIN_CRON_HOURS: int = 24
    RETRAIN_MIN_SAMPLES: int = 500
    DRIFT_THRESHOLD: float = 0.05

    # Mixpanel Telemetry
    MIXPANEL_TOKEN: str = Field("", env="MIXPANEL_TOKEN")

    # Logging
    LOG_LEVEL: str = "INFO"

    def model_post_init(self, __context):
        if not self.DATABASE_URL:
            self.DATABASE_URL = (
                f"mssql+pyodbc://{self.DB_USER}:{self.DB_PASSWORD}"
                f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
                f"?driver={self.DB_DRIVER}&TrustServerCertificate=yes"
            )
        if not self.REDIS_URL:
            self.REDIS_URL = f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/0"
        if not self.RABBITMQ_URL:
            self.RABBITMQ_URL = f"amqp://{self.RABBITMQ_USER}:{self.RABBITMQ_PASSWORD}@{self.RABBITMQ_HOST}:{self.RABBITMQ_PORT}//"
        if not self.CELERY_BROKER_URL:
            self.CELERY_BROKER_URL = self.RABBITMQ_URL or self.REDIS_URL

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
