import json
import os, re
import time
import random
import functools
import requests
import pandas as pd

from config import headers, cookies, data, params

OUTPUT_DIR = "output"
CHECKPOINT_FILE = os.path.join(OUTPUT_DIR, "checkpoint.txt")

API_URL = "http://127.0.0.1:17650"
SECRET = "534b6624-38fd-46bd-a80e-3b8c50283a90"
GROUP_NAME = "GLOBAL"   # 改成你的真实代理组名
# URL_first = "https://xkz.nfra.gov.cn/bx/WkCLMg/getLicence.do"
# URL_true_first =
URL_second = "https://xkz.nfra.gov.cn/bx/WkCqRS/getLicence.do"


NODE_POOL = [
  "🇭🇰 Hong Kong 1",
  # "🇭🇰 Hong Kong 2",
  # "🇭🇰 Hong Kong 3",
  "🇭🇰 Hong Kong 4",
  "🇯🇵 Tokyo 1",
  "🇯🇵 Tokyo 2",
  # "🇯🇵 Tokyo 3",
  # "🇸🇬 Singapore 1",
  "🇸🇬 Singapore 2",
  "🇹🇼 Taiwan 1",
  "🇹🇼 Taiwan 2",
  "🇺🇸 Fremont 1",
  "🇺🇸 Fremont 2",
  "🇺🇸 Fremont 3",
  "🇺🇸 Fremont 4",
  "🇺🇸 Los Angeles 1",
  "🇺🇸 Los Angeles 3",
  "🇺🇸 Los Angeles 5",
  "🇺🇸 Las Vegas",
  "🇺🇸 San Francisco 1",
  "🇺🇸 San Francisco 2",
  "🇺🇸 New York 1",
  "🇬🇧 London 1",
  "🇬🇧 London 2",
  "🇩🇪 Germany 1",
  "🇮🇪 Italy 1",
  "🇦🇺 Sydney 1",
  "🇦🇺 Sydney 2",
  "🇨🇦 Canada 1",
  "🇨🇦 Canada 2",
  "🇫🇷 Paris 1",
  "🇯🇵 Osaka 1",
  "🇯🇵 Osaka 2"
]

API_HEADERS = {
    "Authorization": f"Bearer {SECRET}"
}

PROXIES = {
    "http": "http://127.0.0.1:7890",
    "https": "http://127.0.0.1:7890",
}

def switch_node(group_name: str, node_name: str):
    url = f"{API_URL}/proxies/{group_name}"
    resp = requests.put(
        url,
        headers=API_HEADERS,
        json={"name": node_name},
        timeout=10
    )
    resp.raise_for_status()

def retry(max_retries=10, delay=3, backoff=2, exceptions=(Exception,)):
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
                        raise last_error
        return wrapper
    return decorator

def ensure_output_dir(OUTPUT_DIR = OUTPUT_DIR):
    os.makedirs(OUTPUT_DIR, exist_ok=True)

def save_checkpoint(page: int, CHECKPOINT_FILE = CHECKPOINT_FILE):
    with open(CHECKPOINT_FILE, "w", encoding="utf-8") as f:
        f.write(str(page))

def load_checkpoint(default_page=-1, CHECKPOINT_FILE = CHECKPOINT_FILE) -> int:
    if not os.path.exists(CHECKPOINT_FILE):
        return default_page
    try:
        with open(CHECKPOINT_FILE, "r", encoding="utf-8") as f:
            return int(f.read().strip())
    except Exception:
        return default_page



@retry(
    max_retries=5,
    delay=2,
    backoff=2,
    exceptions=(requests.RequestException, ValueError, KeyError, json.JSONDecodeError)
)
def get_data(page,url):
    payload = data.copy()
    payload["start"] = page*10 #防止爬取结果变成一大坨屎

    node = random.choice(NODE_POOL)
    print(f"[切换节点] 第 {page} 页使用: {node}")
    switch_node(GROUP_NAME, node)
    time.sleep(0.5)  # 给 Clash 一点切换时间

    response = requests.post(

        url,
        params=params,
        cookies=cookies,
        headers=headers,
        data=payload,
        # proxies=PROXIES,
        timeout=20,
    )
    response.raise_for_status()

    result = json.loads(response.text)
    if "datas" not in result:
        raise ValueError(f"返回结果异常: {result}")

    return pd.DataFrame(result["datas"])

def save_page_csv(df: pd.DataFrame, page: int, OUTPUT_DIR = OUTPUT_DIR):
    file_path = os.path.join(OUTPUT_DIR, f"page_{page}.csv")
    df.to_csv(file_path, index=False, encoding="utf-8-sig")
    print(f"[保存] 第 {page} 页 -> {file_path}")

def crawl_all(start_page=None, max_empty_pages=3, sleep_range=(0.2, 0.5)):
    ensure_output_dir()

    if start_page is None:
        last_done_page = load_checkpoint(default_page=-1)
        page = last_done_page + 1
    else:
        page = start_page

    empty_count = 0

    while True:
        print(f"[开始] 正在爬取第 {page} 页")

        try:
            df = get_data(page,url=URL_second)

            # if df.empty:
            #
            #     df = get_data(page,url=URL_first)
            if df.empty:
                empty_count += 1
                print(f"[空页] 第 {page} 页为空，连续空页: {empty_count}/{max_empty_pages}")
                if empty_count >= max_empty_pages:
                    print("[结束] 连续空页达到阈值")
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
            print(f"[中断] 第 {page} 页失败: {e}")
            print("[提示] 下次运行会从最近成功页继续")
            break


def crawl_universal(start_page=None, max_empty_pages=3, sleep_range=(0.2, 0.5),url_list = []):
    ensure_output_dir()

    if start_page is None:
        last_done_page = load_checkpoint(default_page=-1)
        page = last_done_page + 1
    else:
        page = start_page

    empty_count = 0

    while True:
        print(f"[开始] 正在爬取第 {page} 页")

        try:
            df = get_data(page,url=URL_second)

            # if df.empty:
            #
            #     df = get_data(page,url=URL_first)
            if df.empty:
                empty_count += 1
                print(f"[空页] 第 {page} 页为空，连续空页: {empty_count}/{max_empty_pages}")
                if empty_count >= max_empty_pages:
                    print("[结束] 连续空页达到阈值")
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
            print(f"[中断] 第 {page} 页失败: {e}")
            print("[提示] 下次运行会从最近成功页继续")
            break
if __name__ == "__main__":
    crawl_all()