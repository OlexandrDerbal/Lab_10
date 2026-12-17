"""Два способи підключити залежність і два способи обробити запис."""

import csv
from abc import ABC, abstractmethod
from collections.abc import Callable

from .protocols import Notifier
from .services import ConsoleNotifier


class FixedService:
    def __init__(self) -> None:
        self.notifier = ConsoleNotifier()

    def notify(self, text: str) -> None:
        self.notifier.send(text)


class InjectedService:
    def __init__(self, notifier: Notifier) -> None:
        self.notifier = notifier

    def notify(self, text: str) -> None:
        self.notifier.send(text)


class Recorder:
    def __init__(self) -> None:
        self.messages: list[str] = []

    def send(self, message: str) -> None:
        self.messages.append(message)


def parse_csv(line: str) -> tuple[str, int]:
    name, quantity = next(csv.reader([line]))
    return name.strip(), int(quantity)


def validate(record: tuple[str, int]) -> None:
    if not record[0] or record[1] < 0:
        raise ValueError("Хибний запис")


def format_item(record: tuple[str, int]) -> str:
    return f"{record[0]} — {record[1]} шт."


class BaseProcessor(ABC):
    @abstractmethod
    def parse(self, line: str) -> tuple[str, int]: ...

    def process(self, line: str) -> str:
        record = self.parse(line)
        validate(record)
        return format_item(record)


class CsvProcessor(BaseProcessor):
    def parse(self, line: str) -> tuple[str, int]:
        return parse_csv(line)


class Processor:
    def __init__(
        self,
        parser: Callable[[str], tuple[str, int]],
        validator: Callable[[tuple[str, int]], None],
        formatter: Callable[[tuple[str, int]], str],
    ) -> None:
        self.parser = parser
        self.validator = validator
        self.formatter = formatter

    def process(self, line: str) -> str:
        record = self.parser(line)
        self.validator(record)
        return self.formatter(record)


def main() -> None:
    FixedService().notify("Варіант А: повідомлення у консолі")
    recorder = Recorder()
    InjectedService(recorder).notify("Покупку оформлено")
    print("Варіант Б: записано", recorder.messages)
    line = "Миша,4"
    first = CsvProcessor().process(line)
    second = Processor(parse_csv, validate, format_item).process(line)
    print("Наслідування:", first)
    print("Композиція:", second)
    assert first == second
    custom = Processor(parse_csv, validate, lambda x: f"{x[0]} ({x[1]})")
    print("Заміна формату:", custom.process(line))


if __name__ == "__main__":
    main()
