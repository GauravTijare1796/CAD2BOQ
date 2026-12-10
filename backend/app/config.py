from pydantic import model_validator
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite:///./cad2boq.db"
    UPLOAD_DIR: str = "uploads"
    MAX_UPLOAD_MB: int = 50
    SAMPLE_DXF_DIR: str = "data/samples"
    DEFAULT_WALL_HEIGHT: float = 3.0
    DEFAULT_WALL_THICKNESS: float = 0.23
    APP_NAME: str = "CAD2BOQ"
    DEBUG: bool = True
    SECRET_KEY: str = "change-me-in-production"
    TOKEN_EXPIRE_MINUTES: int = 60
    CORS_ORIGINS: list[str] = ["http://localhost:5173"]

    @model_validator(mode='after')
    def validate_security(self):
        if not self.DEBUG and (self.SECRET_KEY == 'change-me-in-production' or len(self.SECRET_KEY) < 32):
            raise ValueError('Set a non-default SECRET_KEY of at least 32 characters in production')
        if '*' in self.CORS_ORIGINS:
            raise ValueError('CORS_ORIGINS must be an explicit allow-list')
        return self

settings = Settings()
