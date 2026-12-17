import pytest
import yaml

from reliable_importer.config import load_config, validate_config
from reliable_importer.exceptions import ConfigError, RecordValidationError
from reliable_importer.validators import validate


@pytest.fixture(params=[0, 3, 100], ids=["zero", "default", "large"])
def minimum(request):
    return request.param


def test_override(config_path, minimum, monkeypatch):
    monkeypatch.setenv("STORE_MIN_STOCK", str(minimum))
    assert load_config(config_path).policy.minimum_stock == minimum
    monkeypatch.delenv("STORE_MIN_STOCK")
    assert load_config(config_path).policy.minimum_stock == 3


def test_invalid_env(monkeypatch, config_path):
    monkeypatch.setenv("STORE_MIN_STOCK", "abc")
    with pytest.raises(ConfigError) as caught:
        load_config(config_path)
    assert isinstance(caught.value.__cause__, ValueError)


@pytest.mark.parametrize(
    "key,value",
    [
        ("processing.categories", []),
        ("processing.categories", ["A", "a"]),
        ("logging.level", "ALL"),
        ("processing.minimum_stock", -1),
        ("input.path", "file.txt"),
        ("output.path", 1),
        ("processing.skip_invalid", 1),
    ],
)
def test_invalid_yaml_values(yaml_text, key, value, tmp_path):
    data = yaml.safe_load(yaml_text)
    section, field = key.split(".")
    data[section][field] = value
    with pytest.raises(ConfigError):
        validate_config(data, tmp_path / "example.yaml")


def test_missing_config(tmp_path):
    with pytest.raises(ConfigError) as caught:
        load_config(tmp_path / "missing.yaml")
    assert isinstance(caught.value.__cause__, FileNotFoundError)


@pytest.mark.parametrize(
    "field,value",
    [
        ("product_id", "1_0"),
        ("quantity", "1.5"),
        ("price", "-0.01"),
        ("price", "NaN"),
        ("category", "Інше"),
        ("name", " "),
    ],
)
def test_malformed_record(config_path, field, value):
    row = dict(product_id="1", name="Миша", category="Техніка", price="20", quantity="3")
    row[field] = value
    with pytest.raises(RecordValidationError):
        validate(row, load_config(config_path).policy)
