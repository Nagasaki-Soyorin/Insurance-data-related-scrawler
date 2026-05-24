"""这是针对完整爬取结果的解析文件，从中可以抽取行政处罚来自的省份"""
"""对接的是新爬取部分"""

import os
import json
import pandas as pd
from bs4 import BeautifulSoup


def read_txt_files_to_dict(folder_path: str, encoding="utf-8") -> dict:
    result = {}

    if not os.path.isdir(folder_path):
        raise NotADirectoryError(f"目录不存在: {folder_path}")

    for filename in os.listdir(folder_path):
        if filename.lower().endswith(".txt"):
            file_path = os.path.join(folder_path, filename)
            try:
                with open(file_path, "r", encoding=encoding) as f:
                    result[filename] = f.read()
            except UnicodeDecodeError:
                # 如果 utf-8 失败，可回退 gbk
                with open(file_path, "r", encoding="gbk", errors="ignore") as f:
                    result[filename] = f.read()

    return result



def parse_json_and_first_level_table(text: str) -> dict:
    """
    解析外层 JSON，只保留 data 的第一级字段；
    同时解析 data['docClob'] 中的第一个表格，返回键值对。
    """
    obj = json.loads(text)

    if "data" not in obj or not isinstance(obj["data"], dict):
        raise ValueError("JSON 中不存在 data 字段或 data 不是 dict")

    data = obj["data"]

    # 1. 先提取 data 第一级字段
    parsed = {}
    for k, v in data.items():
        if k == "docClob":
            continue
        # 只保留简单类型；复杂对象先转 JSON 字符串，避免 df 不好展开
        if isinstance(v, (str, int, float, bool)) or v is None:
            parsed[k] = v
        else:
            parsed[k] = json.dumps(v, ensure_ascii=False)

    # 2. 解析 docClob 中表格
    html = data.get("docClob", "")
    table_data = parse_html_table_level1(html)

    parsed["table_data"] = table_data
    return parsed


def parse_html_table_level1(html: str) -> dict:
    """
    解析 HTML 中第一个表格，尽量提取成 {字段名: 字段值}
    仅做一级解析，不追求处理所有复杂 rowspan/colspan。
    适合你给的这种“左边字段名，右边字段值”的处罚信息表。
    """
    if not html or not isinstance(html, str):
        return {}

    soup = BeautifulSoup(html, "html.parser")
    table = soup.find("table")
    if table is None:
        return {}

    result = {}

    for tr in table.find_all("tr"):
        cells = tr.find_all(["td", "th"])
        row_texts = []

        for cell in cells:
            text = cell.get_text(separator=" ", strip=True)
            text = " ".join(text.split())
            row_texts.append(text)

        # 跳过空行
        row_texts = [x for x in row_texts if x]
        if not row_texts:
            continue

        # 常见情况1：2列，key-value
        if len(row_texts) == 2:
            key, value = row_texts
            result[key] = value

        # 常见情况2：4列，前半组 key-value，后半组 key-value
        elif len(row_texts) == 4:
            key1, value1, key2, value2 = row_texts
            result[key1] = value1
            result[key2] = value2

        # 常见情况3：像你这个表，左边多个单元格拼成字段名，最后一个格子是值
        elif len(row_texts) >= 3:
            key = "".join(row_texts[:-1]).strip()
            value = row_texts[-1].strip()
            if key:
                result[key] = value

    return result

def parse_json_level1_only(text: str) -> dict:
    """
    只解析 JSON 的 data 第一级字段：
    - 所有字段都保留
    - 所有值统一转为 str
    - 不再深入解析（包括 docClob / listTwoItem）
    """
    obj = json.loads(text)

    if "data" not in obj or not isinstance(obj["data"], dict):
        raise ValueError("JSON 中不存在 data 字段或 data 不是 dict")

    data = obj["data"]

    parsed = {}
    for k, v in data.items():
        if isinstance(v, (str, int, float, bool)) or v is None:
            parsed[k] = v
        else:
            # ✅ 关键点：复杂结构全部转字符串，不解析
            parsed[k] = json.dumps(v, ensure_ascii=False)

    return parsed

def parsed_result_to_df_and_csv_all(parsed_result, csv_path: str) -> pd.DataFrame:
    """
    parsed_result 可以是:
    1. 单个 dict
    2. list[dict]

    会自动把其中的 table_data 展开成列，然后保存 csv 并返回 df
    """
    if isinstance(parsed_result, dict):
        parsed_result = [parsed_result]

    if not isinstance(parsed_result, list):
        raise ValueError("parsed_result 必须是 dict 或 list[dict]")

    rows = []
    for item in parsed_result:
        row = {}
        table_data = item.get("table_data", {})

        for k, v in item.items():
            if k == "table_data":
                continue
            row[k] = v

        if isinstance(table_data, dict):
            for k, v in table_data.items():
                row[k] = v

        rows.append(row)

    df = pd.DataFrame(rows)
    df.to_csv(csv_path, index=False, encoding="utf-8-sig")
    return df

def parsed_result_to_df_and_csv(parsed_result, csv_path: str) -> pd.DataFrame:
    if isinstance(parsed_result, dict):
        parsed_result = [parsed_result]

    df = pd.DataFrame(parsed_result)
    df.to_csv(csv_path, index=False, encoding="utf-8-sig")
    return df
# if __name__ == "__main__":
folder_path = r"./完整爬取结果/text"
    # txt_dict = read_txt_files_to_dict(folder_path)
    #
    # parsed_list = []
    # for filename, text in txt_dict.items():
    #     try:
    #         parsed = parse_json_and_first_level_table(text)
    #         parsed["source_file"] = filename
    #         parsed_list.append(parsed)
    #     except Exception as e:
    #         print(f"解析失败: {filename}, error={e}")
    #
    # df = parsed_result_to_df_and_csv(parsed_list, "output.csv")
    # print(df.head())

def iter_txt_files(folder_path: str, encoding="utf-8"):
    for filename in os.listdir(folder_path):
        if filename.lower().endswith(".txt"):
            file_path = os.path.join(folder_path, filename)
            try:
                with open(file_path, "r", encoding=encoding) as f:
                    yield filename, f.read()
            except UnicodeDecodeError:
                with open(file_path, "r", encoding="gbk", errors="ignore") as f:
                    yield filename, f.read()

if __name__ == "__main__":
    folder_path = r"./完整爬取结果/text"

    parsed_list = []

    for i, (filename, text) in enumerate(iter_txt_files(folder_path), 1):
        try:
            parsed = parse_json_level1_only(text)
            parsed["source_file"] = filename
            parsed_list.append(parsed)

            if i % 100 == 0:
                print(f"已处理 {i} 个文件")

        except Exception as e:
            print(f"解析失败: {filename}, error={e}")

    df = parsed_result_to_df_and_csv(parsed_list, "output.csv")
    print(df.head())