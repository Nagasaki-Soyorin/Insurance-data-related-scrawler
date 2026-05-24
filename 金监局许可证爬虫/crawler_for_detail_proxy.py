#!/usr/bin/env python
# -*- coding: utf-8 -*-

import os
import re
import time
import json
import random
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

import pandas as pd
import requests

from config import detail_cookies, detail_headers, detail_params
from mianv1 import ensure_output_dir, load_checkpoint, save_checkpoint


# ============================================================
# 基础配置
# ============================================================

OUTPUT_DIR = "All_branches"
CHECKPOINT_FILE = os.path.join(OUTPUT_DIR, "checkpoint.txt")

URL = "https://xkz.nfra.gov.cn/bx/WkCTIw/showLicenceInfo.do"

# ============================================================
# 快代理隧道配置
# ============================================================

KDL_TUNNEL = "h595.kdltps.com:15818"
KDL_USERNAME = "t17717849970580"
KDL_PASSWORD = "hajimi"

KDL_PROXY = f"http://{KDL_USERNAME}:{KDL_PASSWORD}@{KDL_TUNNEL}/"

PROXIES = {
    "http": KDL_PROXY,
    "https": KDL_PROXY,
}

# ============================================================
# 爬虫参数
# ============================================================

MAX_WORKERS = 50
MAX_RETRIES = 10
REQUEST_TIMEOUT = 15

RETRY_BASE_SLEEP = 1.0

ENABLE_RANDOM_SLEEP = True
SLEEP_RANGE = (0.05, 0.2)

FAILED_LOG_FILE = "failed_pages.csv"

write_lock = threading.Lock()


# ============================================================
# 工具函数
# ============================================================

def is_anti_crawl_text(text: str) -> bool:
    if text is None:
        return True

    if not isinstance(text, str):
        text = str(text)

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

    return any(re.search(pattern, text, re.IGNORECASE) for pattern in anti_patterns)


def is_empty_text(text: str) -> bool:
    if text is None:
        return True

    if not isinstance(text, str):
        text = str(text)

    return text.strip() == ""


def save_page_text(text: str, page: int, output_dir=OUTPUT_DIR):
    file_path = os.path.join(output_dir, f"page_{page}.txt")

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(text)

    print(f"[保存] row={page} -> {file_path}")


def get_value(df, row_num, col_name="id"):
    try:
        return df.iloc[row_num][col_name]
    except IndexError:
        raise IndexError(f"行号 {row_num} 超出范围")
    except KeyError:
        raise KeyError(f"列 {col_name} 不存在")

# ============================================================
# 核心请求函数：快代理隧道版
# ============================================================

FAILED_JSON = "failed_rows.json"
failed_json_lock = threading.Lock()


def append_failed_row(row_index):
    """
    将最终失败的 row_index 追加写入根目录 failed_rows.json
    文件格式为 list，例如:
    [12, 45, 87]
    """

    with failed_json_lock:
        if os.path.exists(FAILED_JSON):
            try:
                with open(FAILED_JSON, "r", encoding="utf-8") as f:
                    data = json.load(f)

                if not isinstance(data, list):
                    data = []

            except Exception:
                data = []
        else:
            data = []

        if row_index not in data:
            data.append(row_index)

            with open(FAILED_JSON, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            print(f"[记录失败] row={row_index} -> {FAILED_JSON}")


def get_detail_data(page_id, url=URL, data=detail_params):
    params = data.copy()
    params["id"] = str(page_id)

    headers = detail_headers.copy()
    headers["Connection"] = "close"

    last_error = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            if ENABLE_RANDOM_SLEEP:
                time.sleep(random.uniform(*SLEEP_RANGE))

            response = requests.post(
                url,
                params=params,
                cookies=detail_cookies,
                headers=headers,
                proxies=PROXIES,
                timeout=REQUEST_TIMEOUT,
            )

            response.raise_for_status()

            text = response.text

            if is_anti_crawl_text(text):
                raise ValueError(f"疑似触发反爬，返回内容: {text[:200]}")

            return text

        except Exception as e:
            last_error = e
            sleep_time = RETRY_BASE_SLEEP * attempt + random.uniform(0, 0.5)

            print(
                f"[重试] id={page_id}, "
                f"{attempt}/{MAX_RETRIES}, "
                f"错误: {e}, "
                f"{sleep_time:.2f}s 后重试"
            )

            time.sleep(sleep_time)

    raise RuntimeError(f"id={page_id} 请求失败，最后错误: {last_error}")


# ============================================================
# 单个任务
# ============================================================

def crawl_one(row_index, page_id):
    try:
        print(f"[开始] row={row_index}, id={page_id}")

        text = get_detail_data(page_id)

        if is_empty_text(text):
            print(f"[空内容] row={row_index}, id={page_id}")

            return {
                "row_index": row_index,
                "page_id": page_id,
                "status": "empty",
                "error": None,
            }

        with write_lock:
            save_page_text(text, row_index, OUTPUT_DIR)
            save_checkpoint(row_index, CHECKPOINT_FILE=CHECKPOINT_FILE)

        print(f"[完成] row={row_index}, id={page_id}")

        return {
            "row_index": row_index,
            "page_id": page_id,
            "status": "success",
            "error": None,
        }

    except Exception as e:
        append_failed_row(row_index)

        print(f"[失败] row={row_index}, id={page_id}, error={e}")

        return {
            "row_index": row_index,
            "page_id": page_id,
            "status": "failed",
            "error": str(e),
        }


# ============================================================
# 多线程主爬虫
# ============================================================

def crawl_universal_all_fast(
    df,
    start_page=None,
    max_workers=MAX_WORKERS,
    failed_log_file=FAILED_LOG_FILE,
):
    ensure_output_dir(OUTPUT_DIR=OUTPUT_DIR)

    if start_page is None:
        last_done_page = load_checkpoint(
            default_page=-1,
            CHECKPOINT_FILE=CHECKPOINT_FILE,
        )
        start_page = last_done_page + 1

    total = len(df)

    if start_page >= total:
        print("[结束] checkpoint 已超过数据长度，无需继续")
        return

    print(f"[启动] 从 row={start_page} 开始，总数={total}, 并发={max_workers}")

    results = []
    failed_rows = []

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {}

        for row_index in range(start_page, total):
            page_id = get_value(df, row_index, col_name="id")

            future = executor.submit(
                crawl_one,
                row_index,
                page_id,
            )

            futures[future] = row_index

        for future in as_completed(futures):
            result = future.result()
            results.append(result)

            if result["status"] == "failed":
                failed_rows.append(result)

    if failed_rows:
        failed_df = pd.DataFrame(failed_rows)
        failed_df.to_csv(failed_log_file, index=False, encoding="utf-8-sig")
        print(f"[失败记录] 已保存 -> {failed_log_file}")

    success_count = sum(1 for x in results if x["status"] == "success")
    empty_count = sum(1 for x in results if x["status"] == "empty")
    failed_count = sum(1 for x in results if x["status"] == "failed")

    print("[结束]")
    print(f"成功: {success_count}")
    print(f"空内容: {empty_count}")
    print(f"失败: {failed_count}")

# ============================================================
# 入口
# ============================================================

if __name__ == "__main__":
    df = pd.read_csv("index.csv")

    crawl_universal_all_fast(
        df=df,
        max_workers=15,
    )