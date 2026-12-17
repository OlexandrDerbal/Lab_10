import sys

import pytest

from domain_app import design, main as shop
from online_store import main as menu
from reliable_importer import main as importer
from stream_processor import main as stream
from stream_processor.dataset import generate

pytestmark = pytest.mark.integration


def test_sale_scenario(capsys):
    shop.main()
    out = capsys.readouterr().out
    assert "1890.90 грн" in out and "Недостатньо товару" in out
    assert "після поповнення: 7411.00 грн" in out


def test_composition_demo(capsys):
    design.main()
    out = capsys.readouterr().out
    assert out.count("Миша — 4 шт.") == 2
    assert "Миша (4)" in out


def test_menu_summary(monkeypatch, capsys):
    answers = iter(
        ["2", "3", "4", "XYZ", "5", "Аудіо", "6", "7", "3", "9", "Техніка", "3", "m", "?", "0"]
    )
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    menu.main()
    out = capsys.readouterr().out
    assert "5912.00 грн" in out and "Товарів не знайдено" in out
    assert "Кількість < 3: Клавіатура, Навушники, Колонки" in out
    assert "Невідома команда" in out and out.count(menu.MENU) == 2


@pytest.mark.parametrize(
    "answers",
    [
        ["1", ""],
        ["1", "Миша", "Аудіо", "-1"],
        ["1", "Миша", "Аудіо", "5", "0.5"],
        ["7", "-1"],
    ],
)
def test_menu_recovers_invalid_data(answers, monkeypatch, capsys):
    values = iter(answers)

    def read(_):
        try:
            return next(values)
        except StopIteration:
            raise EOFError from None

    monkeypatch.setattr("builtins.input", read)
    menu.main()
    assert "Помилка:" in capsys.readouterr().out


@pytest.mark.parametrize(
    "args,expected",
    [
        ([], "5912.00 грн"),
        (["--id", "2"], "Клавіатура"),
        (["--id", "99"], "Збігів немає"),
        (["--first", "2"], "Виведено: 2"),
        (["--category", "невідома"], "Позицій: 0"),
        (["--low", "3"], "Позицій: 3"),
    ],
)
def test_stream_modes(tmp_path, monkeypatch, capsys, args, expected):
    source = tmp_path / "six.csv"
    generate(source, 6)
    monkeypatch.setattr(sys, "argv", ["store-stream", str(source), *args])
    stream.main()
    assert expected in capsys.readouterr().out


@pytest.mark.parametrize(
    "args", [["--batch", "0"], ["--low", "-1"], ["--name", " "], ["--first", "0"], []]
)
def test_stream_bad_input(monkeypatch, args, tmp_path):
    monkeypatch.setattr(sys, "argv", ["store-stream", str(tmp_path / "missing"), *args])
    with pytest.raises(SystemExit) as exc:
        stream.main()
    assert exc.value.code == 2


def test_import_cli_missing_config(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(sys, "argv", ["store-import", str(tmp_path / "none")])
    assert importer.main() == 1
    assert "Помилка" in capsys.readouterr().out


def test_empty_summary(capsys):
    from online_store.display import summary

    summary([], 3)
    output = capsys.readouterr().out
    assert "0.00 грн" in output and "Найдорожчий товар:" not in output
