"""UI syntax and Streamlit AppTest smoke verification across pages."""

from __future__ import annotations

import py_compile

from streamlit.testing.v1 import AppTest

from core.config import BASE_DIR


def test_all_python_files_compile_cleanly() -> None:
    targets = [BASE_DIR / "app.py"] + sorted((BASE_DIR / "pages").glob("*.py"))
    assert len(targets) == 10
    for file_path in targets:
        py_compile.compile(str(file_path), doraise=True)


def test_app_boots_and_renders_overview() -> None:
    at = AppTest.from_file(str(BASE_DIR / "app.py"), default_timeout=15)
    at.run()
    assert not at.exception
    assert any("Good morning, Athira." in t.value for t in at.title)


def test_all_pages_render_without_runtime_errors() -> None:
    page_files = sorted((BASE_DIR / "pages").glob("*.py"))
    for page in page_files:
        at = AppTest.from_file(str(page), default_timeout=15)
        at.run()
        assert not at.exception, f"Runtime exception on {page.name}: {at.exception}"
