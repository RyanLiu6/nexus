from pathlib import Path

import yaml

from nexus.config import merge_glance_config


def test_merge_glance_config_without_private(tmp_path: Path) -> None:
    base = tmp_path / "glance.yml"
    base.write_text(
        yaml.dump(
            {
                "pages": [
                    {
                        "name": "Nexus",
                        "columns": [
                            {
                                "size": "full",
                                "widgets": [
                                    {
                                        "type": "bookmarks",
                                        "groups": [
                                            {
                                                "title": "Public",
                                                "links": [
                                                    {
                                                        "title": "HA",
                                                        "url": "https://ha.example.com",
                                                    }
                                                ],
                                            }
                                        ],
                                    }
                                ],
                            }
                        ],
                    }
                ]
            }
        )
    )

    merged = merge_glance_config(base, tmp_path / "missing.yml")
    groups = merged["pages"][0]["columns"][0]["widgets"][0]["groups"]
    assert len(groups) == 1
    assert groups[0]["title"] == "Public"


def test_merge_glance_config_appends_private_groups_and_pages(tmp_path: Path) -> None:
    base = tmp_path / "glance.yml"
    base.write_text(
        yaml.dump(
            {
                "pages": [
                    {
                        "name": "Nexus",
                        "columns": [
                            {
                                "size": "full",
                                "widgets": [
                                    {
                                        "type": "bookmarks",
                                        "groups": [{"title": "Public", "links": []}],
                                    }
                                ],
                            }
                        ],
                    }
                ]
            }
        )
    )
    private = tmp_path / "private-glance.yml"
    private.write_text(
        yaml.dump(
            {
                "groups": [
                    {
                        "title": "Private",
                        "links": [
                            {"title": "Private App", "url": "https://app.example.com"}
                        ],
                    }
                ],
                "pages": [{"name": "Extra", "columns": []}],
            }
        )
    )

    merged = merge_glance_config(base, private)
    groups = merged["pages"][0]["columns"][0]["widgets"][0]["groups"]
    assert [g["title"] for g in groups] == ["Public", "Private"]
    assert [p["name"] for p in merged["pages"]] == ["Nexus", "Extra"]
