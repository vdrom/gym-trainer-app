from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str
    BOT_TOKEN: str
    WEBAPP_URL: str
    TRAINER_IDS: str = ""

    @property
    def trainer_ids_list(self) -> list[int]:
        if not self.TRAINER_IDS:
            return []
        return [int(x.strip()) for x in self.TRAINER_IDS.split(",") if x.strip()]

    class Config:
        env_file = ".env"


settings = Settings()
