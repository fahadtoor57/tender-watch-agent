from pathlib import Path

import yaml

from tender_watch.collectors.downloader import Downloader
from tender_watch.collectors.epads import EpadsCollector
from tender_watch.collectors.punjab_eproc import PunjabEprocCollector

FIXTURES = Path(__file__).parents[1] / "fixtures" / "html"
CONFIG = yaml.safe_load(Path("config/sources.yaml").read_text(encoding="utf-8"))["sources"]


def parse_fixture(cls, name, fixture):
    collector = cls(CONFIG[name], client=None)
    html = (FIXTURES / fixture).read_text(encoding="utf-8")
    return [collector.normalize(r) for r in collector.parse(html)]


def test_epads():
    [item] = parse_fixture(EpadsCollector, "epads", "epads_sample.html")
    assert item.tender_number == "TS0000000001E"
    assert item.title == "Supply of Laptops"
    assert item.department == "Sample Ministry"
    assert item.closing_at == "2027-01-04T10:30:00+05:00"


def test_punjab():
    [item] = parse_fixture(PunjabEprocCollector, "punjab_eproc", "punjab_sample.html")
    assert item.title == "Road repair"
    assert item.tender_number.startswith("GEN-")
    assert item.document_urls[0].endswith("/docs/a.pdf")


def test_duplicate_download(tmp_path):
    class FakeClient:
        calls = 0

        def get(self, url):
            self.calls += 1
            return type("R", (), {"content": b"%PDF-1.4 test"})()

    client = FakeClient()
    downloader = Downloader(client, root=tmp_path)  # type: ignore[arg-type]
    assert downloader.download("u1", "epads") == downloader.download("u1", "epads")
    downloader.download("u2", "epads")
    assert client.calls == 2
    assert len(list(tmp_path.glob("*/*.pdf"))) == 1
