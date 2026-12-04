from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')
    supabase_url: str = ''
    supabase_anon_key: str = ''
    supabase_service_role_key: str = ''
    supabase_jwt_secret: str = ''
    gemini_api_key: str = ''
    gemini_model: str = 'gemini-3.5-flash-lite'
    openai_api_key: str = ''
    openai_model: str = 'gpt-4o-mini'
    openai_transcription_model: str = 'whisper-1'
    frontend_origins: str = 'http://localhost:5173'
    upload_max_bytes: int = 10_485_760
    rate_limit_per_minute: int = 60
    student_email_domain: str = 'drsnsrcas.ac.in'
settings = Settings()
