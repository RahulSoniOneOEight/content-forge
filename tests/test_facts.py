"""tools/check_facts.py: the online fact provenance check (httpx replaced by a fake page)."""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import check_facts  # noqa: E402

PAGES = {"https://shop.example/p": "<html><body><h1>Tapri Flask</h1><p>Keeps drinks hot for 12\u00a0hours.</p>"
                                   "<script>var x = '72 hours';</script></body></html>"}


class Resp:
    def __init__(self, text, status=200):
        self.text, self.status_code = text, status


def write_plan(run, facts):
    run.mkdir(parents=True, exist_ok=True)
    (run / "plan.json").write_text(json.dumps({"facts": facts}), encoding="utf-8")


def test_found_and_not_found(tmp_path, monkeypatch, capsys):
    import httpx
    monkeypatch.setattr(httpx, "get", lambda url, **kw: Resp(PAGES[url]))
    run = tmp_path / "run"
    write_plan(run, [
        {"id": "F01", "text": "Keeps drinks hot for 12 hours", "source_quote": "Keeps drinks hot for 12 hours.",
         "source_url": "https://shop.example/p"},
        {"id": "F02", "text": "72 hours", "source_quote": "72 hours", "source_url": "https://shop.example/p"}])
    assert check_facts.check(run) == 1
    out = capsys.readouterr().out
    assert "OK          F01" in out and "NOT FOUND   F02" in out  # script text does not count as page copy


def test_unreachable_source_is_an_error(tmp_path, monkeypatch, capsys):
    import httpx
    monkeypatch.setattr(httpx, "get", lambda url, **kw: Resp("blocked", status=403))
    run = tmp_path / "run"
    write_plan(run, [{"id": "F01", "text": "x", "source_quote": "x", "source_url": "https://shop.example/p"}])
    assert check_facts.check(run) == 1
    assert "UNREACHABLE F01" in capsys.readouterr().out
