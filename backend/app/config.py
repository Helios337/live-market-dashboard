from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    feed: str = "simulated"
    symbols: str = "BTCUSDT,ETHUSDT"
    backend_port: int = 4300
    redis_url: str = ""
    database_url: str = ""
    start_notional: float = 0.0
    # Optional shared-secret auth. Empty = no auth (offline/dev default).
    # When set, /api requires the X-API-Key header (health stays public)
    # and /ws/stream requires ?key=<api_key>.
    api_key: str = ""

    @property
    def symbol_list(self) -> list[str]:
        return [s.strip().upper() for s in self.symbols.split(",") if s.strip()]

    @property
    def use_redis(self) -> bool:
        return bool(self.redis_url)

    @property
    def use_postgres(self) -> bool:
        return bool(self.database_url) and self.database_url.startswith("postgresql")


settings = Settings()
