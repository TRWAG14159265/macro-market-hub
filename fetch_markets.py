#!/usr/bin/env python3
"""Fetch 10Y macro/market data (Yahoo Finance v8 + FRED CSV + TWSE BFI82U + CBC rate).

Zero API keys required. Uses only Python standard library!
Outputs: data/market_data.json & data/twse_inst.json (resumable cache).
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import time
import urllib.parse
import urllib.request
from datetime import date, timedelta
from pathlib import Path

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

YAHOO_SYMBOLS = {
    "TWII": "^TWII",
    "TW0050": "0050.TW",
    "SPX": "^GSPC",
    "NDX": "^IXIC",
    "SOX": "^SOX",
    "USDTWD": "TWD=X",
    "DXY": "DX-Y.NYB",
    "USDJPY": "JPY=X",
    "EURUSD": "EURUSD=X",
    "TLT": "TLT",
    "GOLD": "GC=F",
    "WTI": "CL=F",
    "BRENT": "BZ=F",
    "VIX": "^VIX",
}

US_SECTOR_ETFS = {
    "XLK": "科技",
    "XLF": "金融",
    "XLV": "醫療保健",
    "XLE": "能源",
    "XLI": "工業",
    "XLP": "必需消費(食品)",
    "XLY": "非必需消費",
    "XLB": "原物料",
    "XLRE": "房地產",
    "XLU": "公用事業",
    "XLC": "通訊服務",
}

TW_SECTOR_PROXIES = {
    "0052.TW": "科技(0052)",
    "00891.TW": "半導體(00891)",
    "0055.TW": "金融(0055)",
    "1216.TW": "食品(統一)",
    "2603.TW": "航運(長榮)",
    "2002.TW": "鋼鐵(中鋼)",
    "1301.TW": "塑化(台塑)",
    "2412.TW": "電信(中華電)",
    "2501.TW": "營建(國建)",
    "1101.TW": "水泥(台泥)",
}

FRED_SERIES = {
    "US10Y": "DGS10",
    "US2Y": "DGS2",
    "US3M": "DGS3MO",
    "T10Y2Y": "T10Y2Y",
    "FEDRATE": "DFF",
}

# 台灣央行重貼現率調整紀錄（公告生效日, 利率 %）
CBC_DISCOUNT_HISTORY = [
    ("2016-01-01", 1.625),
    ("2016-03-25", 1.500),
    ("2016-07-01", 1.375),
    ("2020-03-20", 1.125),
    ("2022-03-18", 1.375),
    ("2022-06-17", 1.500),
    ("2022-09-23", 1.625),
    ("2022-12-16", 1.750),
    ("2023-03-24", 1.875),
    ("2024-03-22", 2.000),
]

# Yahoo fallback for US yields when FRED times out
YAHOO_YIELD_FALLBACK = {
    "US10Y": "^TNX",
    "US3M": "^IRX",
}

# U.S. Treasury official daily yield curve CSV fallback (exact 3M / 2Y / 10Y)
def fetch_us_treasury_csv(years: int = 10) -> dict[str, list[list]]:
    cur_y = date.today().year
    res: dict[str, list[list]] = {"US3M": [], "US2Y": [], "US10Y": []}
    for y in range(cur_y - years + 1, cur_y + 1):
        url = (
            f"https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
            f"daily-treasury-rates.csv/{y}/all?type=daily_treasury_yield_curve"
            f"&field_tdr_date_value={y}&page&_format=csv"
        )
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=25) as resp:
                text = resp.read().decode("utf-8-sig")
            reader = csv.DictReader(io.StringIO(text))
            rows = []
            for row in reader:
                ds_raw = (row.get("Date") or "").strip()
                if not ds_raw:
                    continue
                parts = ds_raw.split("/")
                if len(parts) != 3:
                    continue
                ds = f"{int(parts[2]):04d}-{int(parts[0]):02d}-{int(parts[1]):02d}"
                rows.append((ds, row))
            rows.sort(key=lambda x: x[0])
            for ds, row in rows:
                for k, col in (("US3M", "3 Mo"), ("US2Y", "2 Yr"), ("US10Y", "10 Yr")):
                    val = (row.get(col) or "").strip()
                    if val:
                        try:
                            res[k].append([ds, round(float(val), 4)])
                        except ValueError:
                            pass
        except Exception as exc:
            print(f"  [WARN] Treasury CSV {y}: {exc}")
    for k in res:
        seen = {}
        for d_s, v in res[k]:
            seen[d_s] = v
        res[k] = [[d_s, seen[d_s]] for d_s in sorted(seen.keys())]
    return res


def compute_spread(a_pts: list[list], b_pts: list[list]) -> list[list]:
    bm = {d: v for d, v in b_pts}
    return [[d, round(v - bm[d], 4)] for d, v in a_pts if d in bm]


def fetch_yahoo(symbol: str, years: int = 10) -> list[list]:
    end_ts = int(time.time())
    start_ts = end_ts - years * 366 * 86400
    enc = urllib.parse.quote(symbol, safe="")
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{enc}?period1={start_ts}&period2={end_ts}&interval=1d"
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    res = data["chart"]["result"][0]
    ts_list = res.get("timestamp") or []
    closes = ((res.get("indicators") or {}).get("quote") or [{}])[0].get("close") or []
    out = []
    seen = set()
    for ts, c in zip(ts_list, closes):
        if c is None:
            continue
        d_str = time.strftime("%Y-%m-%d", time.gmtime(ts))
        if d_str in seen:
            continue
        seen.add(d_str)
        out.append([d_str, round(float(c), 4)])
    return out


def fetch_fred(series_id: str, start_date: str) -> list[list]:
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}&cosd={start_date}"
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as resp:
        text = resp.read().decode("utf-8-sig")
    out = []
    reader = csv.reader(io.StringIO(text))
    next(reader, None)
    for row in reader:
        if len(row) < 2 or not row[0] or row[1] in ("", "."):
            continue
        try:
            out.append([row[0].strip(), round(float(row[1]), 4)])
        except ValueError:
            continue
    return out


def fetch_twse_bfi82u_day(d: date) -> dict | None:
    ds = d.strftime("%Y%m%d")
    url = f"https://www.twse.com.tw/rwd/zh/fund/BFI82U?date={ds}&type=day&response=json"
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=20) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    # Strict date check: never save redirected data from a different date
    if payload.get("stat") != "OK" or not payload.get("data") or str(payload.get("date", "")) != ds:
        return None
    foreign = 0.0
    trust = 0.0
    dealer = 0.0
    for row in payload["data"]:
        name = str(row[0]).strip()
        try:
            diff_yi = float(str(row[3]).replace(",", "").strip()) / 1e8  # 元 -> 億元
        except Exception:
            continue
        if "外資及陸資" in name and "自營" not in name:
            foreign += diff_yi
        elif "外資自營商" in name:
            foreign += diff_yi
        elif "投信" in name:
            trust += diff_yi
        elif "自營商" in name and "外資" not in name:
            dealer += diff_yi
    return {
        "foreign": round(foreign, 2),
        "trust": round(trust, 2),
        "dealer": round(dealer, 2),
        "total": round(foreign + trust + dealer, 2),
    }


def fetch_finmind_inst(start_date: str) -> dict:
    """Batch fetch Taiwan market-wide institutional investors (1 request, no API key needed)."""
    url = (
        f"https://api.finmindtrade.com/api/v4/data"
        f"?dataset=TaiwanStockTotalInstitutionalInvestors&start_date={start_date}"
    )
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    rows = payload.get("data") or []
    by_date: dict[str, dict[str, float]] = {}
    for r in rows:
        ds = str(r.get("date") or "").strip()
        nm = str(r.get("name") or "").strip()
        if not ds or nm == "total":
            continue
        try:
            diff_yi = (float(r.get("buy") or 0) - float(r.get("sell") or 0)) / 1e8
        except Exception:
            continue
        rec = by_date.setdefault(ds, {"foreign": 0.0, "trust": 0.0, "dealer": 0.0, "total": 0.0})
        if "Foreign" in nm:
            rec["foreign"] += diff_yi
        elif "Investment_Trust" in nm:
            rec["trust"] += diff_yi
        elif "Dealer" in nm:
            rec["dealer"] += diff_yi
    out = {}
    for ds in sorted(by_date.keys()):
        r = by_date[ds]
        f, t, dl = round(r["foreign"], 2), round(r["trust"], 2), round(r["dealer"], 2)
        out[ds] = {"foreign": f, "trust": t, "dealer": dl, "total": round(f + t + dl, 2)}
    return out


def update_twse_inst(cache_path: Path, lookback_days: int = 365, sleep_sec: float = 1.5) -> dict:
    if cache_path.exists():
        cache = json.loads(cache_path.read_text(encoding="utf-8"))
    else:
        cache = {}

    today = date.today()
    start_d = today - timedelta(days=lookback_days)

    # Primary: FinMind batch API (1 HTTP request, exact historical values)
    try:
        fm = fetch_finmind_inst(start_d.isoformat())
        if fm:
            cache.update(fm)
            cache_sorted = {k: cache[k] for k in sorted(cache.keys())}
            cache_path.write_text(json.dumps(cache_sorted, ensure_ascii=False), encoding="utf-8")
            print(f"[OK] FinMind 三大法人：{len(cache_sorted)} 交易日（本次取得 {len(fm)} 日）")
            return cache_sorted
    except Exception as exc:
        print(f"  [WARN] FinMind fallback to TWSE: {exc}")

    # Fallback: TWSE BFI82U with strict payload['date'] check
    cur = today
    fetched = 0
    consecutive_3xx = 0
    while cur >= start_d:
        if cur.weekday() < 5:
            ds = cur.isoformat()
            if ds not in cache:
                try:
                    rec = fetch_twse_bfi82u_day(cur)
                    consecutive_3xx = 0
                    if rec is not None:
                        cache[ds] = rec
                        fetched += 1
                except Exception as exc:
                    msg = str(exc)
                    print(f"  [WARN] TWSE {ds}: {msg[:90]}")
                    if "307" in msg or "308" in msg or "429" in msg:
                        consecutive_3xx += 1
                        if consecutive_3xx >= 4:
                            print("  [STOP] TWSE 連續限流（307/308），已先停止並保留已抓到的資料。")
                            break
                        time.sleep(3.0)
                if sleep_sec > 0:
                    time.sleep(sleep_sec)
        cur -= timedelta(days=1)

    cache_sorted = {k: cache[k] for k in sorted(cache.keys())}
    cache_path.write_text(json.dumps(cache_sorted, ensure_ascii=False), encoding="utf-8")
    print(f"[OK] TWSE 三大法人：{len(cache_sorted)} 交易日（本次新增 {fetched} 日）")
    return cache_sorted


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--years", type=int, default=10)
    parser.add_argument("--twse-days", type=int, default=90, help="TWSE 三大法人回抓天數（排程日常可用 14）")
    parser.add_argument("--twse-sleep", type=float, default=1.5, help="TWSE 請求間隔秒數（避免 307/308 限流）")
    parser.add_argument("--skip-twse", action="store_true")
    parser.add_argument("--skip-fred", action="store_true")
    parser.add_argument("--out-dir", default="data")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    start_date = (date.today() - timedelta(days=args.years * 366)).isoformat()

    series: dict[str, list[list]] = {}
    for key, sym in YAHOO_SYMBOLS.items():
        try:
            pts = fetch_yahoo(sym, years=args.years)
            series[key] = pts
            print(f"[OK] Yahoo {key} ({sym}): {len(pts)} pts (latest {pts[-1] if pts else '-'})")
        except Exception as exc:
            print(f"[ERR] Yahoo {key} ({sym}): {exc}")
            series[key] = []

    if not args.skip_fred:
        for key, sid in FRED_SERIES.items():
            try:
                pts = fetch_fred(sid, start_date=start_date)
                series[key] = pts
                print(f"[OK] FRED {key} ({sid}): {len(pts)} pts (latest {pts[-1] if pts else '-'})")
            except Exception as exc:
                print(f"[WARN] FRED {key} ({sid}) failed: {exc}")
                series[key] = []

    # Fallback 1: U.S. Treasury official CSV for exact 3M / 2Y / 10Y if any FRED yield is missing
    if any(not series.get(k) for k in ("US3M", "US2Y", "US10Y")):
        print("[INFO] 改由美國財政部官方 CSV 補齊美債殖利率（3M / 2Y / 10Y）...")
        t_data = fetch_us_treasury_csv(years=args.years)
        for k in ("US3M", "US2Y", "US10Y"):
            if not series.get(k) and t_data.get(k):
                series[k] = t_data[k]
                print(f"[OK] Treasury {k}: {len(series[k])} pts (latest {series[k][-1]})")

    # Fallback 2: Yahoo ^TNX / ^IRX if still missing
    for k, sym in YAHOO_YIELD_FALLBACK.items():
        if not series.get(k):
            try:
                pts = fetch_yahoo(sym, years=args.years)
                series[k] = pts
                print(f"[OK] Yahoo fallback {k} ({sym}): {len(pts)} pts (latest {pts[-1] if pts else '-'})")
            except Exception as exc:
                print(f"[WARN] Yahoo fallback {k} ({sym}): {exc}")

    # Compute 10Y-2Y spread locally if FRED T10Y2Y timed out
    if not series.get("T10Y2Y") and series.get("US10Y") and series.get("US2Y"):
        series["T10Y2Y"] = compute_spread(series["US10Y"], series["US2Y"])
        print(f"[OK] Computed T10Y2Y locally: {len(series['T10Y2Y'])} pts (latest {series['T10Y2Y'][-1]})")

    twse_cache = {}
    if not args.skip_twse:
        twse_cache = update_twse_inst(out_dir / "twse_inst.json", lookback_days=args.twse_days, sleep_sec=args.twse_sleep)
    elif (out_dir / "twse_inst.json").exists():
        twse_cache = json.loads((out_dir / "twse_inst.json").read_text(encoding="utf-8"))

    # Fetch US 11 SPDR sectors & TW 10 sector proxies (compact: last 3 years daily is plenty for YTD/1Y/3Y & keeps HTML small)
    sectors: dict[str, dict] = {"US": {}, "TW": {}}
    sec_years = min(args.years, 5)
    for sym, label in US_SECTOR_ETFS.items():
        try:
            pts = fetch_yahoo(sym, years=sec_years)
            sectors["US"][sym] = {"label": label, "pts": pts}
            print(f"[OK] Sector US {sym} ({label}): {len(pts)} pts")
        except Exception as exc:
            print(f"[WARN] Sector US {sym}: {exc}")
    for sym, label in TW_SECTOR_PROXIES.items():
        try:
            pts = fetch_yahoo(sym, years=sec_years)
            sectors["TW"][sym] = {"label": label, "pts": pts}
            print(f"[OK] Sector TW {sym} ({label}): {len(pts)} pts")
        except Exception as exc:
            print(f"[WARN] Sector TW {sym}: {exc}")

    # Build step-series for CBC discount rate aligned with latest date
    latest_d = date.today().isoformat()
    cbc_steps = [[d, r] for d, r in CBC_DISCOUNT_HISTORY] + [[latest_d, CBC_DISCOUNT_HISTORY[-1][1]]]

    payload = {
        "updated_at": time.strftime("%Y-%m-%d %H:%M TST", time.gmtime(time.time() + 8 * 3600)),
        "series": series,
        "sectors": sectors,
        "cbc_steps": cbc_steps,
        "twse_inst": twse_cache,
    }
    out_path = out_dir / "market_data.json"
    out_path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"[OK] {out_path} ({out_path.stat().st_size/1024:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
