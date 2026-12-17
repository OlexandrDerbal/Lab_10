from collections.abc import Generator
from contextlib import closing
from logging import Logger

from domain_app.models import InventoryItem

from .exceptions import RecordValidationError
from .exporters import export
from .models import Config, Stats
from .readers import read_rows
from .validators import validate


def accepted(cfg: Config, stats: Stats, log: Logger) -> Generator[InventoryItem, None, None]:
    with closing(read_rows(cfg.source)) as rows:
        for line, row in rows:
            stats.total += 1
            try:
                item = validate(row, cfg.policy)
            except RecordValidationError as error:
                stats.invalid += 1
                log.warning("Рядок %d: %s", line, error)
                if not cfg.policy.skip_invalid:
                    raise
            else:
                stats.valid += 1
                if item.quantity < cfg.policy.minimum_stock:
                    stats.low += 1
                    log.warning(
                        "Рядок %d: малий запас, ID %d, %d шт.", line, item.id, item.quantity
                    )
                else:
                    yield item


def process(cfg: Config, stats: Stats, log: Logger) -> None:
    log.info("Початок імпорту, skip_invalid=%s", cfg.policy.skip_invalid)
    with closing(accepted(cfg, stats, log)) as items:
        stats.exported = export(items, cfg.target)
