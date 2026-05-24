import json
import os
import time
import random
import functools

import requests
import pandas as pd

from config import headers, cookies, data, params


OUTPUT_DIR = "output"
CHECKPOINT_FILE = os.path.join(OUTPUT_DIR, "checkpoint.txt")
PROXY_POOL = [
    "http://127.0.0.1:7891",
    "http://127.0.0.1:7892",
    "http://127.0.0.1:7893",
]

#========================================================
#                    工具函数
#========================================================
def get_proxy():
    proxy = random.choice(PROXY_POOL)
    return {
        "http": proxy,
        "https": proxy,
    }

def retry(max_retries=5, delay=3, backoff=2, exceptions=(Exception,)):
    """
    多次重试装饰器
    :param max_retries: 最大重试次数
    :param delay: 初始等待时间（秒）
    :param backoff: 退避倍数
    :param exceptions: 捕获的异常类型
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            current_delay = delay
            last_error = None

            for attempt in range(1, max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_error = e
                    print(f"[重试] 第 {attempt}/{max_retries} 次失败: {e}")

                    if attempt < max_retries:
                        sleep_time = current_delay + random.uniform(0.5, 1.5)
                        print(f"[等待] {sleep_time:.2f} 秒后重试...")
                        time.sleep(sleep_time)
                        current_delay *= backoff
                    else:
                        print("[失败] 已达到最大重试次数")
                        raise last_error

        return wrapper
    return decorator


def ensure_output_dir():
    os.makedirs(OUTPUT_DIR, exist_ok=True)


def save_checkpoint(page: int):
    with open(CHECKPOINT_FILE, "w", encoding="utf-8") as f:
        f.write(str(page))


def load_checkpoint(default_page=0) -> int:
    """
    读取断点页码
    返回值表示“最后成功完成的页码”
    下次应从 last_page + 1 开始
    """
    if not os.path.exists(CHECKPOINT_FILE):
        return default_page

    try:
        with open(CHECKPOINT_FILE, "r", encoding="utf-8") as f:
            return int(f.read().strip())
    except Exception:
        return default_page


@retry(max_retries=5, delay=2, backoff=2, exceptions=(requests.RequestException, ValueError, KeyError, json.JSONDecodeError))
def get_data(page):
    """
    只爬一页
    page: start 参数
    """
    payload = data.copy()
    payload["start"] = page
    proxies = get_proxy()

    response = requests.post(
        "https://xkz.nfra.gov.cn/bx/WkCLMg/getLicence.do",
        params=params,
        cookies=cookies,
        headers=headers,
        proxies = get_proxy(),
        data=payload,
        timeout=20,
    )

    response.raise_for_status()

    result = json.loads(response.text)

    if "datas" not in result:
        raise ValueError(f"返回结果异常，未找到 datas 字段: {result}")

    rows = result["datas"]

    if not isinstance(rows, list):
        raise ValueError(f"datas 字段不是 list: {rows}")

    return pd.DataFrame(rows)


def save_page_csv(df: pd.DataFrame, page: int):
    """
    每页保存一个 csv
    """
    file_path = os.path.join(OUTPUT_DIR, f"page_{page}.csv")
    df.to_csv(file_path, index=False, encoding="utf-8-sig")
    print(f"[保存] 第 {page} 页已保存到 {file_path}")


def crawl_all(start_page=None, max_empty_pages=1, sleep_range=(5, 7)):
    """
    循环爬取
    :param start_page: 指定起始页；如果为 None，则自动从断点继续
    :param max_empty_pages: 连续多少次空页后停止
    :param sleep_range: 每页之间随机休眠
    """
    ensure_output_dir()

    if start_page is None:
        last_done_page = load_checkpoint(default_page=-1)
        page = last_done_page + 1
    else:
        page = start_page

    empty_count = 0

    while True:
        print(f"[开始] 正在爬取第 {page} 页...")

        try:
            df = get_data(page)

            # 空页判断
            if df.empty:
                empty_count += 1
                print(f"[提示] 第 {page} 页为空，连续空页次数: {empty_count}/{max_empty_pages}")

                if empty_count >= max_empty_pages:
                    print("[结束] 连续空页达到阈值，停止爬取")
                    break
            else:
                empty_count = 0
                save_page_csv(df, page)
                save_checkpoint(page)

            sleep_time = random.uniform(*sleep_range)
            print(f"[休眠] {sleep_time:.2f} 秒")
            time.sleep(sleep_time)

            page += 1

        except Exception as e:
            print(f"[中断] 第 {page} 页爬取失败，可能触发反爬或网络异常: {e}")
            print("[提示] 程序停止。下次重新运行后会从最近成功页继续。")
            break


if __name__ == "__main__":
    crawl_all()