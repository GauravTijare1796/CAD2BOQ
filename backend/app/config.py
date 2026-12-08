from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite:///./cad2boq.db"
    UPLOAD_DIR: str = "uploads"
    MAX_UPLOAD_MB: int = 50
    SAMPLE_DXF_DIR: str = "data/samples"
    DEFAULT_WALL_HEIGHT: float = 3.0
    DEFAULT_WALL_THICKNESS: float = 0.23
    APP_NAME: str = "CAD2BOQ"

settings = Settings()
