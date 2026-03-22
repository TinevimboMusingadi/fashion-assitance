"""Test config loads and paths exist. Run: pytest tests/ -v"""
import os
import sys

_parent = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _parent not in sys.path:
    sys.path.insert(0, _parent)
os.chdir(_parent)

import config


def test_project_root_exists():
    assert config.PROJECT_ROOT.is_dir()


def test_screenshots_dir_exists():
    config.SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    assert config.SCREENSHOTS_DIR.is_dir()


def test_playwright_profile_dir_exists():
    config.PLAYWRIGHT_PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    assert config.PLAYWRIGHT_PROFILE_DIR.is_dir()


def test_screen_dimensions_positive():
    assert config.SCREEN_WIDTH > 0
    assert config.SCREEN_HEIGHT > 0


def test_model_name_set():
    assert isinstance(config.MODEL_NAME, str)
    assert len(config.MODEL_NAME) > 0
