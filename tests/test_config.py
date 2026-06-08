from pathlib import Path

from macro_daily.config import load_sources


def test_load_sources_filters_disabled(tmp_path: Path):
    path = tmp_path / "sources.yaml"
    path.write_text(
        """
sources:
  - id: enabled-source
    name: Enabled Source
    type: rss
    url: https://example.com/rss.xml
    language: en
    category: central_bank
    weight: 1.2
    enabled: true
  - id: disabled-source
    name: Disabled Source
    type: rss
    url: https://example.com/disabled.xml
    language: zh
    category: media
    weight: 0.5
    enabled: false
""",
        encoding="utf-8",
    )

    sources = load_sources(path)

    assert len(sources) == 1
    assert sources[0].id == "enabled-source"
    assert sources[0].weight == 1.2
