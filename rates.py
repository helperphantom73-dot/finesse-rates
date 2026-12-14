# -*- coding: utf-8 -*-
import json, os, time, requests
from datetime import datetime, timezone

NAVASAN_URL = "https://raw.githubusercontent.com/HosseinOdd/Navasan-API/main/data/gold.json"
GLOBAL_URL = "https://api.gold-api.com/price/XAU"  # اختیاری؛ اگر کار نکرد نادیده گرفته می‌شود
OUT = "rates.json"
MESGHAL_G = 4.6083
MAX_JUMP_PCT = 3.0       # جهش بیشتر از این، تا ۳ اجرا نگه داشته می‌شود
STALE_HOURS = 12
GLOBAL_DIFF_PCT = 1.5


def fetch_json(url):
    r = requests.get(url, timeout=30, headers={"User-Agent": "finesse-rates"})
    r.raise_for_status()
    return r.json()


def val(d, k):
    try:
        v = float(d[k]["value"])
        return v if v > 0 else None
    except Exception:
        return None


def load_old():
    if os.path.exists(OUT):
        try:
            with open(OUT, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def build():
    old = load_old()

    def keep_old(status):
        if not old:
            print("منبع خراب است و داده قبلی ندارم")
            raise SystemExit(1)
        old["status"] = status
        return old

    try:
        nav = fetch_json(NAVASAN_URL)
    except Exception as e:
        print("خطای منبع:", type(e).__name__)
        return keep_old("source_failed")

    g18 = val(nav, "18ayar")
    if not g18 or not (1_000_000 < g18 < 500_000_000):
        print("عدد ۱۸ عیار نامعتبر است")
        return keep_old("source_invalid")

    prev = old.get("gram18")
    held = old.get("held_count", 0)
    if prev and abs(g18 - prev) / prev * 100 > MAX_JUMP_PCT and held < 3:
        old["status"] = "anomaly_held"
        old["held_count"] = held + 1
        return old

    ts = int(nav["18ayar"].get("date", 0))
    age_h = (time.time() - ts) / 3600 if ts else 999
    status = "stale" if age_h > STALE_HOURS else "ok"

    usd = val(nav, "usd_xau")
    gcheck = "unavailable"
    try:
        ref = float(fetch_json(GLOBAL_URL)["price"])
        if usd and ref:
            bad = abs(usd - ref) / ref * 100 > GLOBAL_DIFF_PCT
            gcheck = "mismatch" if bad else "ok"
            if bad and status == "ok":
                status = "source_mismatch"
    except Exception:
        pass

    coins = {"emami": "sekkeh", "bahar": "bahar", "nim": "nim",
             "rob": "rob", "gerami": "gerami"}
    return {
        "unit": "toman",
        "status": status,
        "global_check": gcheck,
        "source": "navasan",
        "source_ts": ts,
        "source_time": datetime.fromtimestamp(ts, timezone.utc).isoformat() if ts else None,
        "gram18": g18,
        "mesghal18": round(g18 * MESGHAL_G),
        "ounce_usd": usd,
        "abshodeh_mesghal": val(nav, "abshodeh"),
        "coins": {k: val(nav, v) for k, v in coins.items()},
        "held_count": 0,
    }


def main():
    data = build()
    new = json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True)
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8") as f:
            if f.read() == new:
                print("بدون تغییر")
                return
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(new)
    print("rates.json بروز شد | وضعیت:", data["status"])


if __name__ == "__main__":
    main()
