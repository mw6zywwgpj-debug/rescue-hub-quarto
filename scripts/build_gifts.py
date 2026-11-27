#!/usr/bin/env python3
"""Generate public gift data from ALL worksheets in one private XLSX workbook.

Input : private_excel/物资捐赠记录.xlsx
Output: data/gifts_records.json

Uses only the Python standard library. No Excel/pandas package required.
Pickup codes, addresses, telephone numbers and other unapproved columns are NEVER exported.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
import json
import posixpath
import re
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / 'private_excel' / '物资捐赠记录.xlsx'
DESTINATION = ROOT / 'data' / 'gifts_records.json'

MAIN_CATEGORIES = (
    '食物加饮用水', '毛毯、被褥与窝垫', '医疗、卫生与护理',
    '衣物与取暖', '生活设备'
)
XML = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main',
       'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
REL_NS = '{http://schemas.openxmlformats.org/package/2006/relationships}'
MAIN_NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'

ALIASES = {
    'name': {'捐赠人', '捐赠者', '捐赠昵称', '昵称', '群昵称', '姓名', '捐赠人昵称'},
    'item': {'捐赠物资', '捐赠物品', '物资', '物品', '物资名称', '物品名称', '品名'},
    'qty': {'数量', '数量规格', '规格数量', '捐赠数量', '物资数量', '数量及规格'},
    'category': {'大类', '类别', '分类', '物资类别'},
}


def normalise_heading(value: str) -> str:
    return re.sub(r'[\s\u3000:：/（）()]', '', value).strip()


def value_to_text(value: str) -> str:
    value = str(value or '').strip()
    return re.sub(r'\.0$', '', value) if re.fullmatch(r'-?\d+\.0', value) else value


def cell_col(cell_address: str) -> int:
    match = re.match(r'[A-Z]+', cell_address.upper())
    if not match:
        return 0
    col = 0
    for character in match.group():
        col = col * 26 + (ord(character) - ord('A') + 1)
    return col - 1


def read_xlsx(path: Path):
    """Yield (worksheet_name, rows), including sheets with blank preamble rows."""
    with ZipFile(path) as archive:
        names = set(archive.namelist())
        strings = []
        if 'xl/sharedStrings.xml' in names:
            root = ET.fromstring(archive.read('xl/sharedStrings.xml'))
            strings = [''.join(n.text or '' for n in si.iter(MAIN_NS + 't'))
                       for si in root.findall('m:si', XML)]

        wb_root = ET.fromstring(archive.read('xl/workbook.xml'))
        rel_root = ET.fromstring(archive.read('xl/_rels/workbook.xml.rels'))
        relationships = {node.get('Id'): node.get('Target')
                         for node in rel_root.findall(REL_NS + 'Relationship')}

        for sheet in wb_root.findall('m:sheets/m:sheet', XML):
            sheet_name = sheet.get('name', '未命名工作表')
            rid = sheet.get('{' + XML['r'] + '}id')
            target = relationships.get(rid)
            if not target:
                raise ValueError(f'无法定位工作表：{sheet_name}')
            sheet_path = (target.lstrip('/') if target.startswith('/') else
                          posixpath.normpath(posixpath.join('xl', target)))
            sheet_root = ET.fromstring(archive.read(sheet_path))
            rows = []
            for row in sheet_root.findall('m:sheetData/m:row', XML):
                entries = {}
                for cell in row.findall('m:c', XML):
                    col = cell_col(cell.get('r', 'A'))
                    kind = cell.get('t', '')
                    v = cell.find('m:v', XML)
                    if kind == 'inlineStr':
                        inline = cell.find('m:is', XML)
                        text = (''.join(x.text or '' for x in inline.iter(MAIN_NS + 't'))
                                if inline is not None else '')
                    elif v is None or v.text is None:
                        text = ''
                    elif kind == 's':
                        text = strings[int(v.text)]
                    elif kind == 'b':
                        text = '是' if v.text == '1' else '否'
                    else:
                        text = v.text
                    entries[col] = value_to_text(text)
                rows.append([entries.get(i, '') for i in range(max(entries, default=-1) + 1)])
            yield sheet_name, rows


def header_map(row):
    lookup = {normalise_heading(v): i for i, v in enumerate(row) if v}
    found = {}
    for key, words in ALIASES.items():
        for word in words:
            if normalise_heading(word) in lookup:
                found[key] = lookup[normalise_heading(word)]
                break
    return found if 'name' in found and 'item' in found else None


def get(row, cols, key):
    col = cols.get(key)
    return row[col].strip() if col is not None and col < len(row) else ''


def classify(item: str, explicit: str):
    if explicit:
        for category in MAIN_CATEGORIES:
            if explicit == category:
                return category
        if explicit in {'食品与饮水', '食物与饮用水', '食品与饮用水'}:
            return '食物加饮用水'
        if explicit in {'毛毯被褥与窝垫', '毛毯被褥'}:
            return '毛毯、被褥与窝垫'
        if explicit in {'医疗卫生与护理', '医疗与卫生护理'}:
            return '医疗、卫生与护理'
        if explicit in {'衣物取暖', '取暖'}:
            return '衣物与取暖'

    if item.strip() in {'厚子', '待定', '不详', '未知'}:
        return '待核对'
    if re.search(r'电水壶|一氧化碳|传感器|照明灯|电灯|不锈钢|不鏽鋼|水桶|插座|配电', item):
        return '生活设备'
    if re.search(r'毛毯|棉被|厚被|被子|垫被|毯子|猫窝|狗窝|宠物窝|床垫|猫垫|暖垫|厚垫|毛毡|绒布|窝垫', item):
        return '毛毯、被褥与窝垫'
    if re.search(r'药|喷雾|碘|棉签|膏|葡萄糖|护手霜|消毒|抽[纸紙]|毛巾|面霜|润唇|潤唇|腰贴|腰貼|止血|万花油|萬花油|伤口|傷口', item):
        return '医疗、卫生与护理'
    if re.search(r'煤|炭|暖宝宝|暖貼|暖贴|暖手|取暖|鞋|靴|袜|襪|手套|围脖|圍脖|围巾|圍巾|衣|保暖帽|棉拖|裤|褲|背心|防风|防風', item):
        return '衣物与取暖'
    if re.search(r'狗粮|猫粮|犬粮|貓糧|狗糧|鸡胸|雞胸|鱼油|魚油|冻干|凍乾|肉|零食|大米|玉米|麦片|麥片|藕粉|五黑粉|牛奶|蛋白粉|八宝粥|八寶粥|鸡蛋|雞蛋|饮用水|飲用水|矿泉水|礦泉水|怡宝|怡寶|梨膏|鱼粮|兔粮', item):
        return '食物加饮用水'
    return '待分类'


def subcategory(category: str, item: str):
    if category == '食物加饮用水':
        if re.search(r'狗粮|狗糧|猫粮|貓糧|犬粮|魚糧|鱼粮|兔粮', item):
            return '宠物主粮'
        if re.search(r'鸡胸|雞胸|肉|冻干|凍乾|零食', item):
            return '宠物肉类与零食'
        if re.search(r'饮用水|飲用水|矿泉水|礦泉水|怡宝|怡寶', item):
            return '饮用水'
        if re.search(r'大米|玉米|麦片|麥片|藕粉|五黑粉', item):
            return '粮食与谷物'
        return '食品及营养品'
    if category == '毛毯、被褥与窝垫':
        if re.search(r'毛毯|棉被|厚被|被子|垫被|毯子', item):
            return '毛毯与被褥'
        if re.search(r'猫窝|狗窝|宠物窝|床垫|猫垫|暖垫|厚垫|窝垫', item):
            return '猫狗窝、床垫与暖垫'
        return '保暖织物'
    if category == '医疗、卫生与护理':
        if '葡萄糖' in item:
            return '葡萄糖补给'
        if re.search(r'棉签|消毒|护手霜|抽[纸紙]|毛巾|面霜|润唇', item):
            return '消毒、清洁与日常护理'
        return '药品与外用护理'
    if category == '衣物与取暖':
        if re.search(r'煤|炭', item):
            return '煤炭与燃料'
        if re.search(r'暖贴|暖貼|暖宝宝|暖手', item):
            return '暖贴与暖手宝'
        return '衣服鞋帽'
    if category == '生活设备':
        return '家用及安全用品'
    return '待核对'


def jin_weight(quantity: str):
    """Count a weight only when a single unambiguous numeric weight is given."""
    matches = re.findall(r'(\d+(?:\.\d+)?)\s*(千克|公斤|kg|KG|斤|克|g|G)', quantity)
    if len(matches) != 1:
        return None
    number, unit = matches[0]
    try:
        amount = Decimal(number)
    except InvalidOperation:
        return None
    if unit in ('千克', '公斤', 'kg', 'KG'):
        return amount * 2
    if unit in ('克', 'g', 'G'):
        return amount / 500
    return amount


def display_num(decimal):
    return int(decimal) if decimal == decimal.to_integral_value() else float(decimal)


def main():
    if not SOURCE.exists():
        if DESTINATION.exists():
            print('提醒：当前环境没有私有 Excel，将沿用已生成的公开 JSON。')
            print('这通常用于无原始工作簿的公开部署环境，不会更新统计数据。')
            return
        sys.exit(f'缺少物资 Excel: {SOURCE}\n请把文件放在 private_excel/物资捐赠记录.xlsx')

    records = []
    total_rows = 0
    incomplete = 0
    sheets_read = []
    duplicate_signatures = Counter()
    donor_names = set()
    for sheet_name, rows in read_xlsx(SOURCE):
        if sheet_name.startswith('_') or sheet_name in ('说明', '统计', '汇总', '模板', '使用说明'):
            print(f'跳过辅助工作表: {sheet_name}')
            continue
        header = None
        header_i = None
        for i, row in enumerate(rows[:40]):
            found = header_map(row)
            if found:
                header, header_i = found, i
                break
        if header is None:
            print(f'提醒：工作表「{sheet_name}」没有找到捐赠人、捐赠物资表头，未读取')
            continue
        sheet_count = 0
        for row in rows[header_i + 1:]:
            name = get(row, header, 'name')
            item = get(row, header, 'item')
            qty = get(row, header, 'qty')
            if not (name or item):
                continue
            if name in {'捐赠人', '合计', '总计', '统计', '备注', '日期', '小计'} or item in {'合计', '总计'}:
                continue
            total_rows += 1
            sheet_count += 1
            if name:
                donor_names.add(name)
            if not item:
                incomplete += 1
                continue  # Never publish a package-code-only record as an actual donated item.
            name = name or '昵称未登记'
            category = classify(item, get(row, header, 'category'))
            records.append({'name': name, 'item': item, 'qty': qty,
                            'category': category, 'subcategory': subcategory(category, item)})
            duplicate_signatures[(name, item, qty)] += 1
        sheets_read.append(sheet_name)
        print(f'{sheet_name}: {sheet_count} 条登记（含待补充物品的记录）')

    if not sheets_read:
        sys.exit('没有可读取的工作表，请检查表头是否包含「捐赠人」「捐赠物资」「数量」')

    weights = {'dog': Decimal(0), 'cat': Decimal(0), 'mixed': Decimal(0)}
    unknown_food_weight = Counter()
    for record in records:
        item = record['item'].replace(' ', '')
        # Mixed pet feed must not be counted as pure dog food.
        dog = any(x in item for x in ('狗粮', '狗糧', '犬粮'))
        cat = any(x in item for x in ('猫粮', '貓糧'))
        if not (dog or cat):
            continue
        kind = 'mixed' if dog and cat else ('dog' if dog else 'cat')
        amount = jin_weight(record['qty'])
        if amount is None:
            unknown_food_weight[kind] += 1
        else:
            weights[kind] += amount

    categories = [{'name': name, 'count': sum(r['category'] == name for r in records)}
                  for name in MAIN_CATEGORIES]
    pending = sum(r['category'] not in MAIN_CATEGORIES for r in records)
    summary = {
        'total_entries': total_rows,
        'named_items': len(records),
        'missing_item_entries': incomplete,
        'distinct_nicknames': len(donor_names),
        'dog_food_jin': display_num(weights['dog']),
        'cat_food_jin': display_num(weights['cat']),
        'mixed_food_jin': display_num(weights['mixed']),
        'unweighted_dog_food_entries': unknown_food_weight['dog'],
        'unweighted_cat_food_entries': unknown_food_weight['cat'],
        'pending_classification': pending,
        'sheet_count': len(sheets_read),
    }
    DESTINATION.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        'generated_at': datetime.now().astimezone().strftime('%Y-%m-%d %H:%M'),
        'summary': summary,
        'categories': categories,
        'records': records,
    }
    DESTINATION.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'生成：{DESTINATION.relative_to(ROOT)}')
    print(f'总登记 {total_rows} 条，明确物品 {len(records)} 条，昵称 {summary["distinct_nicknames"]} 个')
    print(f'狗粮 {summary["dog_food_jin"]} 斤，猫粮 {summary["cat_food_jin"]} 斤，混合粮 {summary["mixed_food_jin"]} 斤')
    if pending:
        print(f'需人工分类：{pending} 条。新物品可在 Excel 增加「类别」列。')
    if incomplete:
        print(f'仅有昵称、未写物品的登记：{incomplete} 条（不公开物品详情）。')
    # Informational only: repeated same quantities can be legitimate separate gifts.
    repeat_patterns = sum(n - 1 for n in duplicate_signatures.values() if n > 1)
    if repeat_patterns:
        print(f'提示：{repeat_patterns} 条记录与其他记录的昵称/物品/数量相同，未自动删除，可能是不同包裹。')


if __name__ == '__main__':
    main()
