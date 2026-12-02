"""Wiring: build a Bot from configuration (live Pro API, dev keyless, or offline fixtures)."""
from __future__ import annotations

import os

from .cache import TTLCache
from .cmc import CMCClient
from .config import Config
from .fixtures import FixtureCMC
from .handlers import Bot
from .llm import build_llm
from .market import MarketService
from .store import Store


class ConfigError(Exception):
    pass


def build_client(cfg: Config):
    mode = cfg.cmc_mode
    if mode == "fixtures":
        return FixtureCMC()
    if mode == "pro":
        return CMCClient(api_key=cfg.cmc_api_key, base_url=cfg.cmc_base_url)
    if mode == "keyless":
        return CMCClient(keyless=True, base_url=cfg.cmc_base_url)
    raise ConfigError(
        "No data source. Set CMC_API_KEY (Pro API), or for local dev only CMC_ALLOW_KEYLESS=1 / CTM_FIXTURES=1."
    )


def build_bot(cfg: Config, db_path: str | None = None) -> Bot:
    client = build_client(cfg)
    market = MarketService(client, cfg, TTLCache())
    path = db_path if db_path is not None else os.path.join(cfg.data_dir, "ctm.sqlite3")
    return Bot(market, Store(path), cfg, build_llm(cfg))
