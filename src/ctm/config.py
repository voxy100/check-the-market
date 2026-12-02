"""Configuration, read from environment variables (and an optional .env file)."""
from __future__ import annotations

import os
from dataclasses import dataclass, field


def _bool(v: str | None, default: bool = False) -> bool:
    if v is None or v == "":
        return default
    return v.strip().lower() in {"1", "true", "yes", "on"}


def _int(v: str | None, default: int) -> int:
    try:
        return int(v) if v not in (None, "") else default
    except ValueError:
        return default


@dataclass
class Config:
    cmc_api_key: str = ""
    telegram_token: str = ""
    fiat_primary: str = "IDR"
    fiat_secondary: str = "USD"
    allow_keyless: bool = False
    use_fixtures: bool = False
    ttl_quotes: int = 30
    ttl_listings: int = 60
    ttl_movers: int = 60
    ttl_trending: int = 300
    ttl_sentiment: int = 300
    llm_provider: str = "none"
    llm_base_url: str = "https://api.openai.com/v1"
    llm_api_key: str = ""
    llm_model: str = ""
    llm_rewrite: bool = False
    allowed_user_ids: set[int] = field(default_factory=set)
    user_rate_per_min: int = 12
    data_dir: str = "./data"
    alert_poll_seconds: int = 60
    cmc_base_url: str = "https://pro-api.coinmarketcap.com"

    @classmethod
    def from_env(cls, load_dotenv_file: bool = True) -> "Config":
        if load_dotenv_file:
            try:
                from dotenv import load_dotenv

                load_dotenv()
            except ImportError:  # python-dotenv is optional at runtime
                pass
        e = os.environ.get
        allowed = {int(x) for x in (e("ALLOWED_USER_IDS") or "").split(",") if x.strip().isdigit()}
        return cls(
            # CMC_API_KEY is our name; CMC_PRO_API_KEY is the name used in CMC's own docs/SDKs.
            cmc_api_key=(e("CMC_API_KEY") or e("CMC_PRO_API_KEY") or "").strip(),
            telegram_token=(e("TELEGRAM_BOT_TOKEN") or "").strip(),
            fiat_primary=(e("FIAT_PRIMARY") or "IDR").upper(),
            fiat_secondary=(e("FIAT_SECONDARY") or "USD").upper(),
            allow_keyless=_bool(e("CMC_ALLOW_KEYLESS")),
            use_fixtures=_bool(e("CTM_FIXTURES")) or _bool(e("ASKMARKET_FIXTURES")),
            ttl_quotes=_int(e("CACHE_TTL_QUOTES"), 30),
            ttl_listings=_int(e("CACHE_TTL_LISTINGS"), 60),
            ttl_movers=_int(e("CACHE_TTL_MOVERS"), 60),
            ttl_trending=_int(e("CACHE_TTL_TRENDING"), 300),
            ttl_sentiment=_int(e("CACHE_TTL_SENTIMENT"), 300),
            llm_provider=(e("LLM_PROVIDER") or "none").lower(),
            llm_base_url=(e("LLM_BASE_URL") or "https://api.openai.com/v1").rstrip("/"),
            llm_api_key=(e("LLM_API_KEY") or "").strip(),
            llm_model=(e("LLM_MODEL") or "").strip(),
            llm_rewrite=_bool(e("LLM_REWRITE")),
            allowed_user_ids=allowed,
            user_rate_per_min=_int(e("USER_RATE_PER_MIN"), 12),
            data_dir=e("DATA_DIR") or "./data",
            alert_poll_seconds=_int(e("ALERT_POLL_SECONDS"), 60),
        )

    @property
    def cmc_mode(self) -> str:
        """'fixtures' | 'pro' | 'keyless' | 'none' - which data source will be used."""
        if self.use_fixtures:
            return "fixtures"
        if self.cmc_api_key:
            return "pro"
        if self.allow_keyless:
            return "keyless"
        return "none"
