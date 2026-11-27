
"""Build the Quarto donation search data and thank-you card.

Input:  private_excel/donation_*.xlsx, across all worksheets.
Output: data/donation_summary.json
        _generated/donation_overview.qmd
        private_excel/本地捐款汇总.csv

WeChat and full Alipay nicknames are searchable by nickname.
Masked Alipay names such as **梅 are searchable by their last character.
The website's search removes emoji but preserves letter case.
"""

from collections import defaultdict
from pathlib import Path
import csv
import json
import re
import unicodedata

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
EXCEL_DIR = ROOT / "private_excel"
DATA_DIR = ROOT / "data"
OVERVIEW_DIR = ROOT / "_generated"

DATA_DIR.mkdir(parents=True, exist_ok=True)
OVERVIEW_DIR.mkdir(parents=True, exist_ok=True)

excel_files = sorted(
    path for path in EXCEL_DIR.glob("donation_*.xlsx")
    if not path.name.startswith("~$")
)
if not excel_files:
    raise FileNotFoundError(
        f"找不到 Excel，请将 donation_A.xlsx 放入 {EXCEL_DIR}"
    )


def masked_alipay_last_character(name):
    """Return last visible character for a masked name such as **梅."""
    match = re.fullmatch(r"[*＊﹡]+\s*([^\s])", name.strip())
    if not match:
        return None
    character = match.group(1)
    if unicodedata.category(character)[0] in ("L", "N"):
        return character
    return None


def get_platform(value):
    platform = "" if pd.isna(value) else str(value).strip()
    if "支付宝" in platform or "支付寶" in platform:
        return "支付宝"
    if "微信" in platform:
        return "微信"
    return None


# 1. Read every worksheet.
# The ID column does not need to have a value.
records = []

for excel_file in excel_files:
    sheets = pd.read_excel(
        excel_file,
        sheet_name=None,
        header=None
    )

    for sheet_name, table in sheets.items():
        header_row = None

        for i in range(min(len(table), 30)):
            cells = [
                str(v).strip() if pd.notna(v) else ""
                for v in table.iloc[i]
            ]
            if {"捐款人", "捐款金额", "平台"}.issubset(cells):
                header_row = i
                break

        if header_row is None:
            print(
                f"Skipped {excel_file.name} / {sheet_name}: 未找到表头"
            )
            continue

        headings = [
            str(v).strip() if pd.notna(v) else ""
            for v in table.iloc[header_row]
        ]

        column = {
            heading: headings.index(heading)
            for heading in ("捐款人", "捐款金额", "平台")
        }

        count = 0

        for _, row in table.iloc[header_row + 1:].iterrows():
            raw_name = row.iloc[column["捐款人"]]
            name = (
                "" if pd.isna(raw_name)
                else str(raw_name).strip()
            )

            raw_amount = row.iloc[column["捐款金额"]]

            if isinstance(raw_amount, str):
                raw_amount = (
                    raw_amount
                    .replace("¥", "")
                    .replace("￥", "")
                    .replace(",", "")
                    .strip()
                )

            amount = pd.to_numeric(
                raw_amount,
                errors="coerce"
            )

            platform = get_platform(
                row.iloc[column["平台"]]
            )

            # Skip blank and summary rows.
            if (
                not name
                or pd.isna(amount)
                or platform is None
            ):
                continue

            records.append({
                "name": name,
                "amount": round(float(amount), 2),
                "platform": platform,
            })

            count += 1

        print(
            f"Read {excel_file.name} / {sheet_name}: "
            f"{count} donations"
        )

if not records:
    raise ValueError(
        "没有找到有效捐款记录，请检查 Excel 列名和平台。"
    )


# 2. Private CSV summary.
# This file must not be published.

private_summary = defaultdict(
    lambda: {"total": 0.0, "count": 0}
)

for record in records:
    key = (record["platform"], record["name"])
    private_summary[key]["total"] += record["amount"]
    private_summary[key]["count"] += 1

with (EXCEL_DIR / "本地捐款汇总.csv").open(
    "w",
    newline="",
    encoding="utf-8-sig"
) as output_file:

    writer = csv.writer(output_file)

    writer.writerow([
        "平台",
        "捐款人",
        "累计捐款金额",
        "笔数"
    ])

    for (platform, name), info in sorted(
        private_summary.items()
    ):
        writer.writerow([
            platform,
            name,
            round(info["total"], 2),
            info["count"]
        ])


# 3. Website search JSON.
# Preserve separate platform results.
# Masked Alipay records remain individual entries.

public_data = []

full_nicknames = defaultdict(
    lambda: {"total": 0.0, "count": 0}
)

for record in records:
    platform = record["platform"]
    name = record["name"]

    masked_char = (
        masked_alipay_last_character(name)
        if platform == "支付宝"
        else None
    )

    if masked_char is not None:
        public_data.append({
            "platform": "支付宝",
            "name": masked_char,
            "search_type": "masked",
            "total": record["amount"],
            "count": 1,
        })

    else:
        info = full_nicknames[(platform, name)]
        info["total"] += record["amount"]
        info["count"] += 1

for (platform, name), info in sorted(
    full_nicknames.items()
):
    public_data.append({
        "platform": platform,
        "name": name,
        "search_type": "nickname",
        "total": round(info["total"], 2),
        "count": info["count"],
    })

json_output = DATA_DIR / "donation_summary.json"

json_output.write_text(
    json.dumps(
        public_data,
        ensure_ascii=False,
        indent=2
    ),
    encoding="utf-8"
)


# 4. Generate a donation-only thank-you card.
# Do not include supplies, dog food or gift statistics.

total_amount = round(
    sum(record["amount"] for record in records),
    2
)

donation_count = len(records)

overview_text = f"""```{{=html}}
<section class="donation-thanks-card" aria-label="善款登记概览">

  <p class="donation-thanks-kicker">
    DONATION RECORDS <span>／ 善款公示</span>
  </p>

  <h2 class="donation-thanks-heading">
    谢谢每一位帮助小院的朋友。
  </h2>

  <div class="donation-thanks-metrics">

    <div class="donation-thanks-primary">
      <p class="donation-thanks-caption">
        目前已登记善款
      </p>

      <p class="donation-thanks-amount">
        <span class="donation-currency">¥</span>{total_amount:,.2f}
      </p>
    </div>

    <div class="donation-thanks-secondary">
      <strong class="donation-thanks-count">
        {donation_count}
      </strong>

      <span class="donation-thanks-count-label">
        笔捐款记录
      </span>
    </div>

  </div>


  

</section>
```
"""

overview_output = (
    OVERVIEW_DIR / "donation_overview.qmd"
)

overview_output.write_text(
    overview_text,
    encoding="utf-8"
)

print(f"Total donations: {donation_count}")
print(f"Total amount: ¥{total_amount:,.2f}")
print(f"Search entries: {len(public_data)}")
print(f"Website JSON: {json_output}")
print(f"Thank-you card: {overview_output}")
