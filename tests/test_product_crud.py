"""Tests for Product Library CRUD, persistent image management, archiving, and cleanup."""

from __future__ import annotations

import io
from pathlib import Path
from PIL import Image
import pytest

from core.config import DATA_DIR
from core.constants import MAX_IMAGE_FILE_SIZE_BYTES
from models.campaign import Campaign
from models.product import Product
from services.image_service import (
    image_ref_to_display_src,
    is_http_url,
    save_uploaded_image,
    validate_image_bytes,
)
from services.product_service import (
    create_product,
    delete_product,
    filter_and_sort_products,
    generate_next_product_id,
    get_campaign_references,
    set_product_status,
    update_product,
)
from utils.file_handler import load_products, save_products


def _make_image_bytes(fmt: str = "PNG", size: tuple[int, int] = (300, 400)) -> bytes:
    buf = io.BytesIO()
    img = Image.new("RGB", size, color=(22, 75, 59))
    img.save(buf, format=fmt)
    return buf.getvalue()


def test_auto_generate_next_product_id() -> None:
    products = load_products(DATA_DIR / "products.json")
    assert generate_next_product_id(products) == "HF013"
    assert generate_next_product_id([]) == "HF001"


def test_image_validation_and_optimization() -> None:
    for fmt, expected_ext in (("JPEG", "jpg"), ("PNG", "png"), ("WEBP", "webp")):
        raw = _make_image_bytes(fmt=fmt, size=(300, 400))
        out, ext = validate_image_bytes(raw)
        assert ext == expected_ext
        assert len(out) > 0

    # Oversized dimensions scaled down preserving 3:4 aspect ratio
    large_raw = _make_image_bytes(fmt="JPEG", size=(2400, 3200))
    opt_bytes, _ = validate_image_bytes(large_raw)
    with Image.open(io.BytesIO(opt_bytes)) as resized:
        assert max(resized.size) == 1600
        assert resized.size == (1200, 1600)

    # Corrupted / unsupported bytes rejected
    with pytest.raises(ValueError, match="Invalid or corrupted"):
        validate_image_bytes(b"not an image payload")

    # Exceeding 10 MB rejected
    with pytest.raises(ValueError, match="10 MB"):
        validate_image_bytes(b"x" * (MAX_IMAGE_FILE_SIZE_BYTES + 1))

    # Unsupported image format (GIF) rejected
    gif_buf = io.BytesIO()
    Image.new("RGB", (50, 50)).save(gif_buf, format="GIF")
    with pytest.raises(ValueError, match="Unsupported image format"):
        validate_image_bytes(gif_buf.getvalue())


def test_create_read_update_archive_delete_product_persistence(tmp_path: Path) -> None:
    catalog_path = tmp_path / "products.json"
    images_dir = tmp_path / "product_images"
    products: list[Product] = []

    img1_ref = save_uploaded_image(_make_image_bytes("PNG"), "HF001", images_dir=images_dir)
    img2_ref = save_uploaded_image(_make_image_bytes("WEBP"), "HF001", images_dir=images_dir)

    assert Path(img1_ref).exists()
    assert Path(img2_ref).exists()
    assert image_ref_to_display_src(img1_ref).startswith("data:image/png;base64,")

    created = create_product(
        products,
        Product(
            product_id="HF001",
            product_name="Emerald Silk Abaya",
            category="Abayas",
            collection="Signature",
            description="Tailored emerald silk silhouette.",
            price=2400.0,
            currency="AED",
            colour="Emerald",
            material="Silk",
            image_url=img1_ref,
            additional_images=[img2_ref],
            availability="In Stock",
            status="Active",
        ),
        products_path=catalog_path,
    )

    # Persists across reload
    reloaded = load_products(catalog_path)
    assert len(reloaded) == 1
    assert reloaded[0].product_name == "Emerald Silk Abaya"
    assert reloaded[0].image_url == img1_ref
    assert reloaded[0].additional_images == [img2_ref]

    # Update replaces primary image & removes img1 from disk while keeping img2
    img3_ref = save_uploaded_image(_make_image_bytes("JPEG"), "HF001", images_dir=images_dir)
    updated_payload = reloaded[0].model_copy(
        update={
            "product_name": "Emerald Silk Abaya - Couture",
            "image_url": img3_ref,
            "additional_images": [img2_ref],
        }
    )
    updated = update_product(reloaded, updated_payload, products_path=catalog_path, images_dir=images_dir)
    assert updated.created_date == created.created_date
    assert not Path(img1_ref).exists()
    assert Path(img2_ref).exists()
    assert Path(img3_ref).exists()

    # Archive & restore
    archived = set_product_status(reloaded, "HF001", "Archived", products_path=catalog_path)
    assert archived.status == "Archived"
    assert filter_and_sort_products(reloaded, status_filter="Active") == []
    assert len(filter_and_sort_products(reloaded, status_filter="Archived")) == 1

    # Campaign reference check & delete preserves campaign
    campaigns = [
        Campaign(
            product_id="HF001",
            product_name="Emerald Silk Abaya",
            campaign_name="Test Campaign",
            objective="Product discovery",
            target_audience="UAE",
            duration=3,
            language="English",
            tone="Elegant",
            strategy="Strategy",
        )
    ]
    refs = get_campaign_references("HF001", campaigns)
    assert len(refs) == 1

    ok, _ = delete_product(reloaded, "HF001", products_path=catalog_path, images_dir=images_dir)
    assert ok is True
    assert load_products(catalog_path) == []
    assert not Path(img2_ref).exists()
    assert not Path(img3_ref).exists()
    assert len(campaigns) == 1  # Campaign preserved intact


def test_shared_image_not_deleted_when_one_product_removed(tmp_path: Path) -> None:
    catalog_path = tmp_path / "products.json"
    images_dir = tmp_path / "product_images"
    shared_img = save_uploaded_image(_make_image_bytes("PNG"), "HF001", images_dir=images_dir)

    products = [
        Product(
            product_id="HF001",
            product_name="Product One",
            category="Abayas",
            description="First item",
            image_url=shared_img,
        ),
        Product(
            product_id="HF002",
            product_name="Product Two",
            category="Abayas",
            description="Second item sharing image",
            image_url=shared_img,
        ),
    ]
    save_products(catalog_path, products)

    delete_product(products, "HF001", products_path=catalog_path, images_dir=images_dir)
    assert Path(shared_img).exists()

    delete_product(products, "HF002", products_path=catalog_path, images_dir=images_dir)
    assert not Path(shared_img).exists()


def test_filter_sort_and_url_validation() -> None:
    assert is_http_url("https://www.hessafalasi.com/products/test") is True
    assert is_http_url("ftp://example.com/a.jpg") is False
    assert is_http_url("not-a-url") is False

    products = load_products(DATA_DIR / "products.json")
    kaftans = filter_and_sort_products(products, category="Kaftans", status_filter="Active")
    assert len(kaftans) == 2
    by_price_desc = filter_and_sort_products(products, sort_by="Price (High–Low)")
    assert by_price_desc[0].price == 3800.0


def test_product_library_ui_filters_and_campaign_studio_active_only() -> None:
    from streamlit.testing.v1 import AppTest
    from core.config import BASE_DIR

    at = AppTest.from_file(str(BASE_DIR / "pages" / "02_product_library.py"), default_timeout=15)
    at.run()
    assert not at.exception
    assert any("Product Library" in t.value for t in at.title)

    # Search narrows down without error
    at.text_input[0].input("Zainah").run()
    assert not at.exception

    # Campaign Studio only lists Active products when one is Archived
    cs = AppTest.from_file(str(BASE_DIR / "pages" / "03_campaign_studio.py"), default_timeout=15)
    cs.run()
    assert not cs.exception
    products = cs.session_state["products"]
    archived_copy = products[0].model_copy(update={"status": "Archived"})
    products[0] = archived_copy
    cs.run()
    assert not cs.exception
    options = cs.selectbox[0].options
    assert not any(archived_copy.product_id in opt for opt in options)
