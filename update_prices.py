import json
import os
import re
from datetime import datetime, timedelta, timezone
import requests
from bs4 import BeautifulSoup

DATA_FILE = "data.json"
TW_TZ = timezone(timedelta(hours=8))

DEFAULT_RATES = {"CN": 4.46, "JP": 0.215, "US": 32.15}

RAW_PRODUCTS = [
    # NAND Wafer
    {"id": "n1", "cat": "nand", "cap": "256Gb", "name": "256Gb TLC Wafer 現貨", "spec": "3D TLC 176層 主流顆粒", "source": {"CN": "中國閃存市場", "JP": "TrendForce JP", "US": "DRAMeXchange"}, "base": {"CN": 13.8, "JP": 285, "US": 1.92}},
    {"id": "n2", "cat": "nand", "cap": "512Gb", "name": "512Gb TLC Wafer 現貨", "spec": "3D TLC 176層 / 232層", "source": {"CN": "中國閃存市場", "JP": "TrendForce JP", "US": "DRAMeXchange"}, "base": {"CN": 26.2, "JP": 540, "US": 3.65}},
    {"id": "n3", "cat": "nand", "cap": "1Tb", "name": "1Tb TLC Wafer 高密度現貨", "spec": "3D TLC 232層旗艦", "source": {"CN": "中國閃存市場", "JP": "TrendForce JP", "US": "DRAMeXchange"}, "base": {"CN": 51.0, "JP": 1055, "US": 7.12}},
    {"id": "n4", "cat": "nand", "cap": "1Tb", "name": "1Tb QLC Wafer 報價", "spec": "3D QLC 企業級應用", "source": {"CN": "中國閃存市場", "JP": "TrendForce JP", "US": "DRAMeXchange"}, "base": {"CN": 42.5, "JP": 880, "US": 5.95}},
    # UFS
    {"id": "u1", "cat": "ufs", "cap": "128GB", "name": "UFS 3.1 128GB 模組", "spec": "智慧型手機主流規格", "source": {"CN": "中國閃存市場", "JP": "TrendForce JP", "US": "DRAMeXchange"}, "base": {"CN": 68, "JP": 1410, "US": 9.5}},
    {"id": "u2", "cat": "ufs", "cap": "256GB", "name": "UFS 4.0 256GB 模組", "spec": "高階旗艦機專用", "source": {"CN": "中國閃存市場", "JP": "TrendForce JP", "US": "DRAMeXchange"}, "base": {"CN": 132, "JP": 2740, "US": 18.4}},
    {"id": "u3", "cat": "ufs", "cap": "512GB", "name": "UFS 4.0 512GB 模組", "spec": "AI 手機高速儲存", "source": {"CN": "中國閃存市場", "JP": "TrendForce JP", "US": "DRAMeXchange"}, "base": {"CN": 248, "JP": 5150, "US": 34.6}},
    {"id": "u4", "cat": "ufs", "cap": "1TB", "name": "UFS 4.0 1TB 旗艦模組", "spec": "頂規旗艦機型配置", "source": {"CN": "中國閃存市場", "JP": "TrendForce JP", "US": "DRAMeXchange"}, "base": {"CN": 485, "JP": 10100, "US": 67.5}},
    # eMMC
    {"id": "e1", "cat": "emmc", "cap": "32GB", "name": "eMMC 5.1 32GB 工控級", "spec": "車載與機上盒常用", "source": {"CN": "中國閃存市場", "JP": "TrendForce JP", "US": "DRAMeXchange"}, "base": {"CN": 18.5, "JP": 385, "US": 2.58}},
    {"id": "e2", "cat": "emmc", "cap": "64GB", "name": "eMMC 5.1 64GB 標準版", "spec": "平板與物聯網裝置", "source": {"CN": "中國閃存市場", "JP": "TrendForce JP", "US": "DRAMeXchange"}, "base": {"CN": 31.0, "JP": 645, "US": 4.32}},
    {"id": "e3", "cat": "emmc", "cap": "128GB", "name": "eMMC 5.1 128GB 高容版", "spec": "入門筆電與車機系統", "source": {"CN": "中國閃存市場", "JP": "TrendForce JP", "US": "DRAMeXchange"}, "base": {"CN": 56.0, "JP": 1160, "US": 7.80}},
    # SSD
    {"id": "s1", "cat": "ssd", "cap": "512GB", "name": "PCIe 4.0 NVMe SSD 512GB", "spec": "讀速 5000MB/s 主流款", "source": {"CN": "京東自營", "JP": "Kakaku.com", "US": "Amazon US"}, "base": {"CN": 269, "JP": 5980, "US": 39.9}},
    {"id": "s2", "cat": "ssd", "cap": "1TB", "name": "PCIe 4.0 NVMe SSD 1TB", "spec": "讀速 7000MB/s 旗艦款", "source": {"CN": "京東自營", "JP": "Kakaku.com", "US": "Amazon US"}, "base": {"CN": 479, "JP": 10800, "US": 69.9}},
    {"id": "s3", "cat": "ssd", "cap": "2TB", "name": "PCIe 4.0 NVMe SSD 2TB", "spec": "讀速 7400MB/s 含快取", "source": {"CN": "京東自營", "JP": "Kakaku.com", "US": "Newegg"}, "base": {"CN": 899, "JP": 19800, "US": 129.9}},
    {"id": "s4", "cat": "ssd", "cap": "4TB", "name": "PCIe 5.0 NVMe SSD 4TB", "spec": "讀速 12000MB/s 頂規", "source": {"CN": "京東自營", "JP": "Amazon JP", "US": "Newegg"}, "base": {"CN": 2499, "JP": 54800, "US": 359.0}},
    # NOR Flash
    {"id": "nor1", "cat": "nor", "cap": "64Mb", "name": "SPI NOR Flash 64Mb", "spec": "標準序列式 3V 消費級", "source": {"CN": "華強北參考價", "JP": "DigiKey JP", "US": "DigiKey US"}, "base": {"CN": 1.85, "JP": 42, "US": 0.28}},
    {"id": "nor2", "cat": "nor", "cap": "128Mb", "name": "SPI NOR Flash 128Mb", "spec": "物聯網與網通設備主流", "source": {"CN": "華強北參考價", "JP": "DigiKey JP", "US": "DigiKey US"}, "base": {"CN": 3.60, "JP": 82, "US": 0.54}},
    {"id": "nor3", "cat": "nor", "cap": "256Mb", "name": "SPI NOR Flash 256Mb", "spec": "高容量 1.8V / 3V 晶片", "source": {"CN": "華強北參考價", "JP": "Mouser JP", "US": "Mouser US"}, "base": {"CN": 7.80, "JP": 175, "US": 1.15}},
    {"id": "nor4", "cat": "nor", "cap": "512Mb", "name": "車規級 NOR Flash 512Mb", "spec": "AEC-Q100 車用電子規格", "source": {"CN": "華強北參考價", "JP": "Mouser JP", "US": "Mouser US"}, "base": {"CN": 18.5, "JP": 410, "US": 2.75}},
    # DRAM
    {"id": "d1", "cat": "dram", "cap": "16GB", "name": "DDR5-5600 16GB 單條", "spec": "桌上型標準時脈模組", "source": {"CN": "京東自營", "JP": "Kakaku.com", "US": "Amazon US"}, "base": {"CN": 319, "JP": 6880, "US": 45.9}},
    {"id": "d2", "cat": "dram", "cap": "32GB", "name": "DDR5-6000 32GB (16GBx2)", "spec": "CL30 電競雙通道套組", "source": {"CN": "京東自營", "JP": "Kakaku.com", "US": "Newegg"}, "base": {"CN": 699, "JP": 15200, "US": 99.9}},
    {"id": "d3", "cat": "dram", "cap": "64GB", "name": "DDR5-6000 64GB (32GBx2)", "spec": "創作者與 AI 開發套組", "source": {"CN": "京東自營", "JP": "Amazon JP", "US": "Amazon US"}, "base": {"CN": 1389, "JP": 29800, "US": 194.9}},
    # SRAM
    {"id": "sr1", "cat": "sram", "cap": "4Mb", "name": "低功耗 SRAM 4Mb", "spec": "工控與醫療儀器常用", "source": {"CN": "華強北現貨", "JP": "Mouser JP", "US": "Mouser US"}, "base": {"CN": 6.50, "JP": 145, "US": 0.95}},
    {"id": "sr2", "cat": "sram", "cap": "16Mb", "name": "非同步高速 SRAM 16Mb", "spec": "網通設備高速緩衝記憶體", "source": {"CN": "華強北現貨", "JP": "DigiKey JP", "US": "DigiKey US"}, "base": {"CN": 22.0, "JP": 485, "US": 3.20}},
    {"id": "sr3", "cat": "sram", "cap": "32Mb", "name": "低功耗工控 SRAM 32Mb", "spec": "穿戴裝置與自動化控制", "source": {"CN": "華強北現貨", "JP": "DigiKey JP", "US": "DigiKey US"}, "base": {"CN": 38.5, "JP": 850, "US": 5.60}},
    {"id": "sr4", "cat": "sram", "cap": "64Mb", "name": "工業級高速 SRAM 64Mb", "spec": "高階基地台與高速交換機", "source": {"CN": "華強北現貨", "JP": "Mouser JP", "US": "Mouser US"}, "base": {"CN": 82.0, "JP": 1820, "US": 11.90}},
    # GPU
    {"id": "g1", "cat": "gpu", "cap": "8GB", "name": "RTX 4060 8GB 顯示卡", "spec": "1080p 主流遊戲卡", "source": {"CN": "京東自營", "JP": "Kakaku.com", "US": "Newegg"}, "base": {"CN": 2299, "JP": 47800, "US": 299.0}},
    {"id": "g2", "cat": "gpu", "cap": "12GB", "name": "RTX 4070 Super 12GB", "spec": "2K 高畫質遊戲主力", "source": {"CN": "京東自營", "JP": "Kakaku.com", "US": "Amazon US"}, "base": {"CN": 4799, "JP": 98800, "US": 599.0}},
    {"id": "g3", "cat": "gpu", "cap": "16GB", "name": "RTX 4080 Super 16GB", "spec": "4K 遊戲與渲染首選", "source": {"CN": "京東自營", "JP": "Amazon JP", "US": "Newegg"}, "base": {"CN": 8199, "JP": 168000, "US": 999.0}},
    {"id": "g4", "cat": "gpu", "cap": "24GB", "name": "RTX 4090 24GB 旗艦卡", "spec": "AI 算力與頂規 4K", "source": {"CN": "中關村在線", "JP": "Kakaku.com", "US": "PCPartPicker"}, "base": {"CN": 14999, "JP": 318000, "US": 1899.0}},
]


def fetch_live_rates():
    try:
        resp = requests.get("https://open.er-api.com/v6/latest/USD", timeout=10)
        resp.raise_for_status()
        rates = resp.json().get("rates", {})
        twd, cny, jpy = rates.get("TWD"), rates.get("CNY"), rates.get("JPY")
        if twd and cny and jpy:
            return {
                "US": round(twd, 3),
                "CN": round(twd / cny, 3),
                "JP": round(twd / jpy, 4),
                "live": True,
            }
    except Exception as e:
        print(f"匯率抓取失敗，改用備用匯率：{e}")
    return {**DEFAULT_RATES, "live": False}


def fetch_dramexchange_spot():
    found = {}
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    try:
        resp = requests.get("https://www.dramexchange.com/", headers=headers, timeout=12)
        if resp.status_code != 200:
            return found
        soup = BeautifulSoup(resp.text, "html.parser")
        for tr in soup.find_all("tr"):
            cols = [c.get_text(strip=True) for c in tr.find_all("td")]
            if len(cols) >= 5:
                name = cols[0]
                avg_str = cols[4].replace(",", "")
                if re.match(r"^\d+(\.\d+)?$", avg_str):
                    val = float(avg_str)
                    if "512Gb" in name and "TLC" in name:
                        found["n2_US"] = val
                    elif "256Gb" in name and "TLC" in name:
                        found["n1_US"] = val
    except Exception as e:
        print(f"公開報價抓取略過：{e}")
    return found


def make_product_entry(p, length):
    return {
        "id": p["id"],
        "cat": p["cat"],
        "cap": p["cap"],
        "name": p["name"],
        "spec": p["spec"],
        "source": p["source"],
        "history": {m: [p["base"][m] for _ in range(length)] for m in ("CN", "JP", "US")},
        "live_updated": False,
    }


def main():
    now_tw = datetime.now(TW_TZ)
    today_str = now_tw.strftime("%Y/%m/%d")
    rates = fetch_live_rates()
    spot_updates = fetch_dramexchange_spot()

    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        dates = [(now_tw - timedelta(days=i)).strftime("%Y/%m/%d") for i in range(29, -1, -1)]
        data = {
            "dates": dates,
            "rates": rates,
            "products": [make_product_entry(p, len(dates)) for p in RAW_PRODUCTS],
        }

    dates = data.get("dates", [])
    existing_ids = {p["id"] for p in data["products"]}
    for p in RAW_PRODUCTS:
        if p["id"] not in existing_ids:
            data["products"].append(make_product_entry(p, len(dates)))

    is_same_day = bool(dates and dates[-1] == today_str)
    if not is_same_day:
        dates.append(today_str)
        dates = dates[-30:]
        data["dates"] = dates

    for p in data["products"]:
        p["live_updated"] = False
        for m in ("CN", "JP", "US"):
            arr = p["history"][m]
            latest_val = arr[-1]
            key = f"{p['id']}_{m}"
            if key in spot_updates:
                latest_val = spot_updates[key]
                p["live_updated"] = True
            if is_same_day:
                arr[-1] = latest_val
            else:
                arr.append(latest_val)
                p["history"][m] = arr[-30:]

    data["rates"] = rates
    data["updated_at"] = now_tw.strftime("%Y/%m/%d %H:%M:%S")
    data["spot_live_count"] = len(spot_updates)

    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"更新完成：{data['updated_at']}，總規格數={len(data['products'])}")


if __name__ == "__main__":
    main()
