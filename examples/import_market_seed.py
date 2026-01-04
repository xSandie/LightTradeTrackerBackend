#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import argparse
import json
from datetime import date, datetime
from pathlib import Path

project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, project_root)

from config.database import db_manager
from core.models import AStockMarket, USStockMarket


def _parse_date(value):
    if value in (None, ""):
        return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, str):
        return date.fromisoformat(value)
    raise ValueError(f"Unsupported date value: {value!r}")


def _parse_datetime(value):
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        return datetime.fromisoformat(value)
    raise ValueError(f"Unsupported datetime value: {value!r}")


def _apply_fields(obj, item: dict, allowed_fields: set):
    for key in allowed_fields:
        if key not in item:
            continue
        value = item[key]
        if key == "listing_date":
            value = _parse_date(value)
        if key in {"last_refreshed_at"}:
            value = _parse_datetime(value)
        setattr(obj, key, value)


def import_seed_file(seed_path: Path, batch_size: int):
    payload = json.loads(seed_path.read_text(encoding="utf-8"))
    market = payload.get("market")
    items = payload.get("items") or []

    if market == "cn":
        model = AStockMarket
        allowed_fields = {
            "symbol",
            "name",
            "industry",
            "listing_date",
            "total_share",
            "market_cap",
            "exchange",
            "is_active",
            "remark",
            "tags",
            "last_refreshed_at",
        }
    elif market == "us":
        model = USStockMarket
        allowed_fields = {
            "symbol",
            "name",
            "industry",
            "listing_date",
            "total_share",
            "market_cap",
            "exchange",
            "is_active",
            "remark",
            "tags",
            "last_refreshed_at",
        }
    else:
        raise ValueError(f"Unsupported market: {market!r}")

    inserted = 0
    updated = 0

    with db_manager.get_session() as session:
        for idx, item in enumerate(items, start=1):
            symbol = (item.get("symbol") or "").strip()
            if not symbol:
                continue

            existing = session.query(model).filter_by(symbol=symbol).first()
            if existing:
                _apply_fields(existing, item, allowed_fields)
                updated += 1
            else:
                obj = model()
                _apply_fields(obj, item, allowed_fields)
                session.add(obj)
                inserted += 1

            if idx % batch_size == 0:
                session.commit()

        session.commit()

    return {"market": market, "inserted": inserted, "updated": updated, "total": len(items)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("seed_files", nargs="+", help="Seed json files exported by the project")
    parser.add_argument("--batch-size", type=int, default=500)
    args = parser.parse_args()

    summaries = []
    for fp in args.seed_files:
        summaries.append(import_seed_file(Path(fp), batch_size=args.batch_size))

    for s in summaries:
        print(f"market={s['market']} total={s['total']} inserted={s['inserted']} updated={s['updated']}")


if __name__ == "__main__":
    main()
