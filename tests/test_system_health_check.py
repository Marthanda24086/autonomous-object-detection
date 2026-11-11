import pytest
from scripts.system_health_check import check_runtime, check_hardware, check_models, check_media

def test_health_check_runtime():
    assert check_runtime() is True

def test_health_check_hardware():
    assert check_hardware() is True

def test_health_check_models():
    assert check_models() is True

def test_health_check_media():
    assert check_media() is True
