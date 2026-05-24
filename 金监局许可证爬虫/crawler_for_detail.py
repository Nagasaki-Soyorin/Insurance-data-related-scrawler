import pandas as pd
import numpy as np
import os, json, re
import requests
import json
import os
import time
import random
import functools
import requests
import pandas as pd

from config import detail_cookies, detail_headers, detail_params
from mianv1 import ensure_output_dir,load_checkpoint,save_page_csv,save_checkpoint,NODE_POOL,retry, switch_node,GROUP_NAME


# OUTPUT_DIR = "output_detail"
# CHECKPOINT_FILE = os.path.join(OUTPUT_DIR, "checkpoint.txt")
OUTPUT_DIR = "All_branches"
CHECKPOINT_FILE = os.path.join(OUTPUT_DIR, "checkpoint.txt")
url = 'https://xkz.nfra.gov.cn/bx/WkCTIw/showLicenceInfo.do'



def is_anti_crawl_text(text: str) -> bool:
    if text is None:
        return True

    if not isinstance(text, str):
        text = str(text)

    lower_text = text.lower()

    anti_patterns = [
        r"访问过于频繁",
        r"操作过于频繁",
        r"请稍后再试",
        r"验证码",
        r"安全验证",
        r"人机验证",
        r"异常请求",
        r"请求异常",
        r"非法请求",
        r"安全拦截",
        r"系统检测到异常",
        r"风险控制",
        r"频繁请求",
        r"重新点击机构名称查看机构详细",
    ]

    return any(re.search(pattern, lower_text, re.IGNORECASE) for pattern in anti_patterns)

def is_empty_text(text: str) -> bool:
    if text is None:
        return True
    if not isinstance(text, str):
        text = str(text)

    return text.strip() == ""

def save_page_text(text: str, page: int, OUTPUT_DIR = OUTPUT_DIR):
    file_path = os.path.join(OUTPUT_DIR, f"page_{page}.txt")
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"[保存] 第 {page} 页 -> {file_path}")

@retry(
    max_retries=5,
    delay=2,
    backoff=2,
    exceptions=(requests.RequestException, ValueError, KeyError, json.JSONDecodeError)
)
def get_detail_data(page, url, data = detail_params):
    # payload = data.copy()
    # payload["start"] = page

    detail_params = data.copy()
    detail_params['id'] = str(page)

    node = random.choice(NODE_POOL)
    print(f"[切换节点] 第 {page} 页使用: {node}")
    switch_node(GROUP_NAME, node)
    time.sleep(1)

    response = requests.post(
        url,
        params=detail_params,
        cookies=detail_cookies,
        headers=detail_headers,
        # data=payload,
        timeout=20,
    )
    response.raise_for_status()

    text = response.text

    # ✅ 新增：反爬检测
    if is_anti_crawl_text(text):
        raise ValueError(f"疑似触发反爬，第 {page} 页返回异常内容: {text[:200]}")

    return text

def crawl_universal(start_page=None, max_empty_pages=3, sleep_range=(0.2, 0.5)):

    ensure_output_dir(OUTPUT_DIR=OUTPUT_DIR)

    import pickle

    with open("list.pkl", "rb") as f:
        crawl_list = pickle.load(f)

    if start_page is None:
        last_done_page = load_checkpoint(default_page=-1, CHECKPOINT_FILE=CHECKPOINT_FILE)
        page = last_done_page + 1
    else:
        page = start_page

    empty_count = 0

    while True:
        print(f"[开始] 正在爬取第 {page} 页")

        try:
            # 在这个位置page的意义发生了转化
            id = crawl_list[page] # 这个list已经sort过了 目的是获取所需要的id

            text = get_detail_data(id, url=url)

            # ✅ 修复：空页判断逻辑
            if is_empty_text(text):
                empty_count += 1
                print(f"[空页] 第 {page} 页为空，连续空页: {empty_count}/{max_empty_pages}")
                if empty_count >= max_empty_pages:
                    print("[结束] 连续空页达到阈值")
                    break
            else:
                empty_count = 0
                save_page_text(text, page)  # ✅ 改为保存文本
                save_checkpoint(page, CHECKPOINT_FILE=CHECKPOINT_FILE)

            sleep_time = random.uniform(*sleep_range)
            print(f"[休眠] {sleep_time:.2f} 秒")
            time.sleep(sleep_time)
            page += 1

        except Exception as e:
            print(f"[中断] 第 {page} 页失败: {e}")
            print("[提示] 下次运行会从最近成功页继续")
            break


def get_value(df, row_num, col_name = "id"):
    """
    根据行号和列名获取 DataFrame 中的值

    参数:
        df: pandas DataFrame
        row_num: 行号（从0开始，按位置）
        col_name: 列名（字符串）

    返回:
        对应单元格的值
    """
    try:
        return df.iloc[row_num][col_name]
    except IndexError:
        return f"行号 {row_num} 超出范围"
    except KeyError:
        return f"列 {col_name} 不存在"


def crawl_universal_all(start_page=None, max_empty_pages=3, sleep_range=(0.2, 0.5), df = None):

    ensure_output_dir(OUTPUT_DIR=OUTPUT_DIR)


    if start_page is None:
        last_done_page = load_checkpoint(default_page=-1, CHECKPOINT_FILE=CHECKPOINT_FILE)
        page = last_done_page + 1
    else:
        page = start_page

    empty_count = 0

    while True:
        print(f"[开始] 正在爬取第 {page} 页")

        try:
            # 在这个位置page的意义发生了转化
            # id = crawl_list[page] # 这个list已经sort过了 目的是获取所需要的id
            page_id = get_value(df, row_num=page, col_name="id")
            text = get_detail_data(page_id, url=url)

            # ✅ 修复：空页判断逻辑
            if is_empty_text(text):
                empty_count += 1
                print(f"[空页] 第 {page} 页为空，连续空页: {empty_count}/{max_empty_pages}")
                if empty_count >= max_empty_pages:
                    print("[结束] 连续空页达到阈值")
                    break
            else:
                empty_count = 0
                save_page_text(text, page)  # ✅ 改为保存文本
                save_checkpoint(page, CHECKPOINT_FILE=CHECKPOINT_FILE)

            sleep_time = random.uniform(*sleep_range)
            print(f"[休眠] {sleep_time:.2f} 秒")
            time.sleep(sleep_time)
            page += 1

        except Exception as e:
            print(f"[中断] 第 {page} 页失败: {e}")
            print("[提示] 下次运行会从最近成功页继续")
            break
if __name__ == '__main__':
    # df = pd.DataFrame()
    # save_page_csv(df,1, OUTPUT_DIR = OUTPUT_DIR)
    # get_detail_data(url,"6190")

    df = pd.read_csv("index.csv")

    crawl_universal_all(df = df)
