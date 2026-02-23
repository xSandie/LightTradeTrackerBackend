#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import argparse
import csv
import json
from pathlib import Path
from typing import Optional

project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, project_root)

from config.database import db_manager
from core.models import Tag, StockTag, AStockMarket, USStockMarket


def _normalize_symbol_market(raw_symbol: str, raw_market: Optional[str], default_market: str):
    symbol = (raw_symbol or "").strip()
    market = (raw_market or "").strip().lower() if raw_market is not None else ""

    if not symbol:
        return None

    upper = symbol.upper()
    if upper.endswith((".SS", ".SZ", ".BJ")):
        symbol = symbol.split(".", 1)[0]
        market = "cn"

    if not market:
        market = default_market.lower()

    if market == "us":
        symbol = symbol.upper()

    return symbol, market


def _read_items_from_txt(path: Path, default_market: str):
    items = []
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if "," in s:
            symbol, market = [p.strip() for p in s.split(",", 1)]
        else:
            symbol, market = s, None
        nm = _normalize_symbol_market(symbol, market, default_market)
        if nm:
            items.append(nm)
    return items


def _read_items_from_csv(path: Path, default_market: str):
    items = []
    with path.open("r", encoding="utf-8", newline="") as f:
        sample = f.read(4096)
        f.seek(0)
        has_header = csv.Sniffer().has_header(sample) if sample else False
        if has_header:
            reader = csv.DictReader(f)
            for row in reader:
                symbol = row.get("symbol") or row.get("code") or row.get("ticker") or ""
                market = row.get("market") or ""
                nm = _normalize_symbol_market(symbol, market or None, default_market)
                if nm:
                    items.append(nm)
        else:
            reader = csv.reader(f)
            for row in reader:
                if not row:
                    continue
                symbol = row[0].strip()
                market = row[1].strip() if len(row) > 1 else None
                nm = _normalize_symbol_market(symbol, market, default_market)
                if nm:
                    items.append(nm)
    return items


def _read_items_from_json(path: Path, default_market: str):
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, dict) and "stocks" in payload:
        payload = payload["stocks"]

    items = []
    if isinstance(payload, list):
        for item in payload:
            if isinstance(item, str):
                s = item.strip()
                if "," in s:
                    symbol, market = [p.strip() for p in s.split(",", 1)]
                else:
                    symbol, market = s, None
                nm = _normalize_symbol_market(symbol, market, default_market)
                if nm:
                    items.append(nm)
            elif isinstance(item, dict):
                symbol = item.get("symbol") or item.get("code") or item.get("ticker") or ""
                market = item.get("market")
                nm = _normalize_symbol_market(symbol, market, default_market)
                if nm:
                    items.append(nm)
    return items


def read_symbol_list(path: Path, default_market: str):
    suffix = path.suffix.lower()
    if suffix in {".txt", ".list"}:
        return _read_items_from_txt(path, default_market)
    if suffix == ".csv":
        return _read_items_from_csv(path, default_market)
    if suffix == ".json":
        return _read_items_from_json(path, default_market)
    return _read_items_from_txt(path, default_market)


def _exists_in_market_table(session, symbol: str, market: str):
    if market == "cn":
        return session.query(AStockMarket.id).filter(AStockMarket.symbol == symbol).first() is not None
    if market == "us":
        return session.query(USStockMarket.id).filter(USStockMarket.symbol == symbol).first() is not None
    return False


def import_watchlist(symbol_file: Path, default_market: str, clear_existing: bool, allow_missing: bool, tag_name: str):
    items = read_symbol_list(symbol_file, default_market)
    unique_items = list(dict.fromkeys(items))

    inserted = 0
    skipped = 0
    missing = 0
    deleted = 0

    with db_manager.get_session() as session:
        tag = session.query(Tag).filter(Tag.name == tag_name).first()
        if not tag:
            tag = Tag(name=tag_name)
            session.add(tag)
            session.flush()

        if clear_existing:
            deleted = session.query(StockTag).filter(StockTag.tag_id == tag.id).delete()
            session.commit()

        for symbol, market in unique_items:
            if not allow_missing and not _exists_in_market_table(session, symbol, market):
                missing += 1
                continue

            exists = session.query(StockTag).filter(
                StockTag.stock_symbol == symbol,
                StockTag.stock_market == market,
                StockTag.tag_id == tag.id,
            ).first()
            if exists:
                skipped += 1
                continue

            session.add(StockTag(stock_symbol=symbol, stock_market=market, tag_id=tag.id))
            inserted += 1

        session.commit()

    return {
        "file": str(symbol_file),
        "total": len(unique_items),
        "inserted": inserted,
        "skipped": skipped,
        "missing": missing,
        "cleared": deleted,
        "tag": tag_name,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("symbol_file", help="Symbol list file (.txt/.csv/.json)")
    parser.add_argument("--market", default="cn", help="Default market when not provided in file")
    parser.add_argument("--clear", action="store_true", help="Clear existing watchlist before import")
    parser.add_argument("--allow-missing", action="store_true", help="Allow tagging symbols not in market tables")
    parser.add_argument("--tag", default="Watchlist", help="Tag name to use for watchlist")
    args = parser.parse_args()

    db_manager.create_tables()

    summary = import_watchlist(
        symbol_file=Path(args.symbol_file),
        default_market=args.market,
        clear_existing=args.clear,
        allow_missing=args.allow_missing,
        tag_name=args.tag,
    )

    print(f"tag={summary['tag']} total={summary['total']} inserted={summary['inserted']} skipped={summary['skipped']} missing={summary['missing']} cleared={summary['cleared']} file={summary['file']}")


if __name__ == "__main__":
    main()
