"""
抓取 IND 官方"认可担保人（劳动/Arbeid）"公开名单。

用法：
    python scraper/fetch_ind_list.py

每次运行会：
1. 从 IND 网站下载最新名单（公司名 + KVK号）
2. 保存为 data/snapshots/YYYY-MM.csv（当月快照）
3. 和上一份快照对比，把"新增公司"和"被移除公司"写入 data/diffs/YYYY-MM.csv

这个脚本每月由 GitHub Actions 自动跑一次（见 .github/workflows/monthly_refresh.yml），
也可以在本地手动跑，用来测试。
"""

import csv
import datetime
import pathlib

import requests
from bs4 import BeautifulSoup

URL = "https://ind.nl/nl/openbaar-register-erkende-referenten/openbaar-register-arbeid"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; KM-sponsor-list-bot/1.0)"}

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
SNAPSHOT_DIR = REPO_ROOT / "data" / "snapshots"
DIFF_DIR = REPO_ROOT / "data" / "diffs"

FIELDNAMES = ["organisatie", "kvk_nummer"]


def fetch_companies():
    """从 IND 页面抓取当前名单，返回 [{"organisatie": ..., "kvk_nummer": ...}, ...]"""
    resp = requests.get(URL, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    table = soup.find("table")
    if table is None or table.find("tbody") is None:
        raise RuntimeError("在IND页面上没有找到名单表格，页面结构可能变了，需要检查脚本。")

    companies = []
    for row in table.find("tbody").find_all("tr"):
        name_cell = row.find("th")
        kvk_cell = row.find("td")
        if name_cell is None or kvk_cell is None:
            continue
        name = name_cell.get_text(strip=True)
        kvk = kvk_cell.get_text(strip=True)
        # 少数机构（如JETRO Amsterdam等）在IND名单里KvK号一栏是空的，保留该行，
        # kvk_nummer留空，而不是整行丢弃。
        if name:
            companies.append({"organisatie": name, "kvk_nummer": kvk})

    if len(companies) < 1000:
        raise RuntimeError(
            f"只抓到 {len(companies)} 家公司，明显不对（应有上万家），先别覆盖数据，检查一下页面结构。"
        )
    return companies


def latest_existing_snapshot(exclude_month=None):
    """找到已有快照里最新的一份（可选排除某个月份，避免和当月自己比较）。"""
    snapshot_dir = SNAPSHOT_DIR
    if not snapshot_dir.exists():
        return None
    files = sorted(snapshot_dir.glob("*.csv"))
    if exclude_month:
        files = [f for f in files if f.stem != exclude_month]
    return files[-1] if files else None


def identity_key(kvk_nummer, organisatie):
    """用KvK号作为对比用的唯一key；极少数机构没有KvK号，就用名字代替，避免它们互相冲突。"""
    return kvk_nummer if kvk_nummer else f"__no_kvk__:{organisatie}"


def read_snapshot(path):
    with path.open(encoding="utf-8") as f:
        return {
            identity_key(row["kvk_nummer"], row["organisatie"]): (row["organisatie"], row["kvk_nummer"])
            for row in csv.DictReader(f)
        }


def save_snapshot(companies, month_key):
    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = SNAPSHOT_DIR / f"{month_key}.csv"
    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(companies)
    return out_path


def save_diff(added, removed, month_key):
    DIFF_DIR.mkdir(parents=True, exist_ok=True)
    out_path = DIFF_DIR / f"{month_key}.csv"
    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["change", "organisatie", "kvk_nummer"])
        writer.writeheader()
        for name, kvk in added.values():
            writer.writerow({"change": "新增", "organisatie": name, "kvk_nummer": kvk})
        for name, kvk in removed.values():
            writer.writerow({"change": "移除", "organisatie": name, "kvk_nummer": kvk})
    return out_path


def main():
    month_key = datetime.date.today().strftime("%Y-%m")

    print("正在从IND官网抓取最新名单...")
    companies = fetch_companies()
    print(f"抓到 {len(companies)} 家公司。")

    previous_path = latest_existing_snapshot(exclude_month=month_key)

    snapshot_path = save_snapshot(companies, month_key)
    print(f"已保存当月快照：{snapshot_path}")

    if previous_path is None:
        print("没有找到更早的快照，跳过对比（这是第一次抓取）。")
        return

    previous = read_snapshot(previous_path)
    current = {
        identity_key(c["kvk_nummer"], c["organisatie"]): (c["organisatie"], c["kvk_nummer"])
        for c in companies
    }

    added = {key: value for key, value in current.items() if key not in previous}
    removed = {key: value for key, value in previous.items() if key not in current}

    diff_path = save_diff(added, removed, month_key)
    print(f"对比上一份快照（{previous_path.name}）：新增 {len(added)} 家，移除 {len(removed)} 家。")
    print(f"变化明细已保存：{diff_path}")


if __name__ == "__main__":
    main()
