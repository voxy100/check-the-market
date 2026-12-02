from ctm import fmt


def test_idr_large_uses_dot_thousands():
    assert fmt.idr(1093787509.89) == "Rp1.093.787.510"


def test_idr_small_and_tiny():
    assert fmt.idr(305.5) == "Rp305,50"
    assert fmt.idr(0.1523) == "Rp0,1523"


def test_usd_formats():
    assert fmt.usd(59431.736) == "$59.431,74"
    assert fmt.usd(0.0421) == "$0,0421"
    assert fmt.usd(None) == "n/a"


def test_compact_usd_indonesian_units():
    assert fmt.compact_usd(2.05e12) == "$2,05 triliun"
    assert fmt.compact_usd(4.12e10) == "$41,20 miliar"


def test_pct_signs_and_flat():
    assert fmt.pct(1.234) == "🟢 +1,23%"
    assert fmt.pct(-1.961) == "🔴 -1,96%"
    assert fmt.pct(0.001) == "⚪ 0,00%"
    assert fmt.pct(None) == "n/a"


def test_wib_converts_utc():
    assert fmt.wib("2026-12-02T17:47:02.000Z") == "3 Des 2026 00:47 WIB"
    assert fmt.wib("garbage") == "n/a"
