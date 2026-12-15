from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    mock_mode: bool = True

    # server-side keys (your own). Users can bring theirs per debate, see llm/registry.py.
    groq_api_key: str = ""
    gemini_api_key: str = ""
    openrouter_api_key: str = ""
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    mistral_api_key: str = ""
    deepseek_api_key: str = ""
    together_api_key: str = ""
    github_token: str = ""

    groq_model: str = "openai/gpt-oss-120b"
    gemini_model: str = "gemini-2.5-flash"
    openrouter_model: str = "openai/gpt-oss-120b:free"
    judge_provider: str = "gemini"

    # Optional JSON object: role -> {"provider": ..., "model": ...} (voter may be a list).
    # Uses the server keys above. This is how you run the mixed-family evaluation.
    role_assignment: str = ""

    # bring-your-own-key and access control
    allow_user_keys: bool = True
    invite_code: str = ""  # empty = open access; set it for a public demo
    trusted_proxy_hops: int = 0  # number of reverse proxies you control in front of the app
    admin_token: str = ""  # enables /api/v1/admin/ops when set; empty = endpoint disabled (404)
    byok_limit_multiplier: int = 4  # debates/day allowed per client when they bring their own keys

    daily_request_cap: int = 800
    debates_per_ip_per_day: int = 5
    default_rounds: int = 2
    max_rounds: int = 3
    n_votes: int = 3
    parallel_votes: bool = True
    entailment_check: bool = True
    smart_queries: bool = True
    max_tokens_per_message: int = 1400
    debate_timeout_s: int = 420
    max_concurrent_debates: int = 2
    database_url: str = "sqlite:///./theconclusion.db"
    cache_dir: str = ".cache"
    cors_origins: str = "http://localhost:5173"
    log_json: bool = False

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    def server_keys(self) -> dict[str, str]:
        keys = {
            "groq": self.groq_api_key,
            "gemini": self.gemini_api_key,
            "openrouter": self.openrouter_api_key,
            "openai": self.openai_api_key,
            "anthropic": self.anthropic_api_key,
            "mistral": self.mistral_api_key,
            "deepseek": self.deepseek_api_key,
            "together": self.together_api_key,
        }
        return {name: key for name, key in keys.items() if key}


@lru_cache
def get_settings() -> Settings:
    return Settings()
