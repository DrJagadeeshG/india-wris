"""Collection loop — geo × agency × date-chunk × page iteration."""

from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Iterable

from india_water_data.client import WrisClient
from india_water_data.config import Config
from india_water_data.datasets import Dataset
from india_water_data.progress import Progress

logger = logging.getLogger(__name__)


@dataclass
class CollectStats:
    requests: int = 0
    successful: int = 0
    failed: int = 0
    records: int = 0
    locations_done: int = 0


def _safe(s: str) -> str:
    return s.replace(" ", "_").replace("/", "_")


def _date_chunks(start: str, end: str, months: int = 12) -> list[tuple[str, str]]:
    cur = datetime.fromisoformat(start)
    end_dt = datetime.fromisoformat(end)
    out: list[tuple[str, str]] = []
    while cur <= end_dt:
        nxt = cur + timedelta(days=months * 30)
        if nxt > end_dt:
            nxt = end_dt
        out.append((cur.strftime("%Y-%m-%d"), nxt.strftime("%Y-%m-%d")))
        cur = nxt + timedelta(days=1)
    return out


class Collector:
    def __init__(self, dataset: Dataset, config: Config | None = None):
        self.dataset = dataset
        self.config = config or Config.from_env()
        self.client = WrisClient(self.config)
        self.stats = CollectStats()
        progress_path = self.config.data_dir / "progress" / f"{dataset.slug}.json"
        self.progress = Progress(progress_path)

    def _save_chunk(
        self,
        data: dict,
        geo: str,
        sub_geo: str,
        agency: str,
        date_range: str,
        page: int,
    ) -> int:
        records = data.get("data") or []
        if not records:
            return 0
        out_dir = self.config.data_dir / "raw" / self.dataset.slug / _safe(geo)
        out_dir.mkdir(parents=True, exist_ok=True)
        fname = f"{_safe(sub_geo)}_{_safe(agency)}_{date_range}_p{page}.json"
        (out_dir / fname).write_text(json.dumps(data, indent=2), encoding="utf-8")
        return len(records)

    def collect_one(
        self,
        geo: str,
        sub_geo: str,
        agency: str,
        start: str,
        end: str,
        months: int = 12,
    ) -> int:
        """Collect every page of every date chunk for one (geo, sub_geo, agency)."""
        key = f"{self.dataset.slug}|{geo}|{sub_geo}|{agency}|{start}|{end}"
        if self.progress.is_done(key):
            logger.debug("Skipping completed: %s", key)
            return 0

        total = 0
        for chunk_start, chunk_end in _date_chunks(start, end, months):
            page = 0
            while True:
                params = {
                    self.dataset.geo_field: geo,
                    self.dataset.sub_geo_field: sub_geo,
                    "agencyName": agency,
                    "startdate": chunk_start,
                    "enddate": chunk_end,
                    "download": "false",
                    "page": page,
                    "size": self.config.page_size,
                }
                self.stats.requests += 1
                data = self.client.post_dataset(self.dataset.path, params)

                if not data or not data.get("data"):
                    if data is None:
                        self.stats.failed += 1
                    else:
                        self.stats.successful += 1
                        msg = data.get("message", "")
                        logger.info(
                            "%s/%s/%s [%s..%s]: %s",
                            geo, sub_geo, agency, chunk_start, chunk_end,
                            msg or "empty response",
                        )
                    break

                self.stats.successful += 1
                records = self._save_chunk(
                    data, geo, sub_geo, agency, f"{chunk_start}_to_{chunk_end}", page
                )
                total += records
                self.stats.records += records

                if len(data["data"]) < self.config.page_size:
                    break
                page += 1
                time.sleep(self.config.request_delay)
            time.sleep(self.config.request_delay)

        self.progress.mark_done(key, total)
        self.stats.locations_done += 1
        return total

    def collect_many(
        self,
        pairs: Iterable[tuple[str, str]],
        agencies: Iterable[str],
        start: str,
        end: str,
        months: int = 12,
    ) -> CollectStats:
        """Iterate over (geo, sub_geo) pairs × agencies."""
        for geo, sub_geo in pairs:
            for agency in agencies:
                try:
                    n = self.collect_one(geo, sub_geo, agency, start, end, months)
                    if n:
                        logger.info(
                            "%s/%s/%s: %d records", geo, sub_geo, agency, n
                        )
                except Exception as exc:
                    logger.error("Error on %s/%s/%s: %s", geo, sub_geo, agency, exc)
        return self.stats
