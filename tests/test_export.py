"""Export manager tests covering Arabic UTF-8 BOM and formula neutralization (TC-016, TC-019, TC-020)."""

from __future__ import annotations

import csv
import io
import json
import re
from pathlib import Path

from core.config import BASE_DIR, DATA_DIR
from services.export_service import export_campaign_csv_bytes, export_campaign_json_bytes
from utils.file_handler import load_products, load_sample_campaign
from utils.text_utils import sanitize_csv_cell


def test_tc016_csv_export_preserves_arabic_and_attribution() -> None:
    product = load_products(DATA_DIR / "products.json")[0]
    campaign = load_sample_campaign(DATA_DIR / "sample_campaign.json")
    csv_bytes = export_campaign_csv_bytes(campaign, product=product)

    # UTF-8 BOM signature check
    assert csv_bytes.startswith(b"\xef\xbb\xbf")
    text = csv_bytes.decode("utf-8-sig")
    reader = list(csv.DictReader(io.StringIO(text)))
    assert len(reader) == len(campaign.content_items)
    assert "عباية" in reader[0]["caption_arabic"]
    assert reader[0]["review_status"] == "DRAFT"
    assert reader[0]["product_url"] == product.product_url


def test_tc019_neutralizes_malicious_spreadsheet_formulas() -> None:
    product = load_products(DATA_DIR / "products.json")[0]
    campaign = load_sample_campaign(DATA_DIR / "sample_campaign.json")
    campaign.content_items[0].content_title = "=CMD|' /C calc'!A0"
    campaign.content_items[0].caption_english = "+SUM(A1:A5)"
    campaign.content_items[1].call_to_action = "@HYPERLINK(\"http://bad\")"
    campaign.content_items[2].visual_direction = " -2+3"

    csv_text = export_campaign_csv_bytes(campaign, product=product).decode("utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(csv_text)))
    assert rows[0]["content_title"].startswith("'=CMD")
    assert rows[0]["caption_english"].startswith("'+SUM")
    assert rows[1]["call_to_action"].startswith("'@HYPERLINK")
    assert rows[2]["visual_direction"].startswith("' -2+3")
    assert sanitize_csv_cell("\t=1+1").startswith("'\t")


def test_json_export_contains_draft_notice_and_source() -> None:
    product = load_products(DATA_DIR / "products.json")[0]
    campaign = load_sample_campaign(DATA_DIR / "sample_campaign.json")
    payload = json.loads(export_campaign_json_bytes(campaign, product=product).decode("utf-8"))
    assert payload["product_source"]["product_id"] == product.product_id
    assert "draft" in payload["draft_notice"].lower()


def test_tc020_no_api_keys_exposed_in_repo_files() -> None:
    gitignore = (BASE_DIR / ".gitignore").read_text(encoding="utf-8")
    assert ".env" in gitignore
    assert "secrets.toml" in gitignore

    key_pattern = re.compile(r"AIza[0-9A-Za-z_-]{20,}")
    for py_or_json in Path(BASE_DIR).rglob("*"):
        if "venv" in py_or_json.parts or ".git" in py_or_json.parts or not py_or_json.is_file():
            continue
        if py_or_json.suffix in {".py", ".json", ".md", ".toml", ".example"}:
            content = py_or_json.read_text(encoding="utf-8", errors="ignore")
            assert not key_pattern.search(content), f"Potential API key found in {py_or_json}"
