import pytest

from ctm.cache import TTLCache
from ctm.config import Config
from ctm.fixtures import FixtureCMC
from ctm.handlers import Bot
from ctm.market import MarketService
from ctm.store import Store


class StrictFixture(FixtureCMC):
    """Fixture client that behaves like a Basic/keyless plan: only ONE convert currency per call."""

    def get(self, path, params=None):
        if "," in str((params or {}).get("convert", "")):
            from ctm.cmc import CMCBadRequest

            raise CMCBadRequest("Your plan is limited to 1 convert options", 400, 400)
        return super().get(path, params)


@pytest.fixture
def client():
    return StrictFixture()


@pytest.fixture
def market(client):
    return MarketService(client, Config(), TTLCache())


@pytest.fixture
def bot(market):
    return Bot(market, Store(":memory:"), Config())
