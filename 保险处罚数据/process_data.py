import requests
import re,os ,json
from bs4 import BeautifulSoup
import pandas as pd
from config import headers
import time
import pickle
from config import headers
from config_loader import load_config
from bs4 import BeautifulSoup
import html
from index_manager import load_pkl_dir, concat_index, get_docID


urls_template = {
    "0-1344": "https://www.nfra.gov.cn/cn/static/data/DocInfo/SelectByDocId/data_docId={docID}.json",
    "1344-1683": "https://www.nfra.gov.cn/cbircweb/DocInfo/SelectByDocId?docId={docID}",
    "now": "https://www.nfra.gov.cn/cn/static/data/DocInfo/SelectByDocId/data_docId={docID}.json",
}

memory_dict = load_config()
headers = memory_dict["detail_headers"]
cookies = memory_dict["detail_cookies"]

# 格式: http://IP:端口
proxy_url = "http://127.0.0.1:7890"

proxies = {
    "http": proxy_url,
    "https": proxy_url,
}

def get_detail_desc(docID):

    url = f"https://www.nfra.gov.cn/cn/static/data/DocInfo/SelectByDocId/data_docId={docID}.json"
    url = urls_template["now"].format(docID=docID)
    try:
        response = requests.get(
            url,
            cookies=cookies,
            headers=headers,
            # proxies=proxies,
        )
        if response.status_code != 200:
            raise ValueError("主任务失败了！")
    except ValueError:

        try:
            print("启动clash")
            response = requests.get(
                url,
                cookies=cookies,
                headers=headers,
                proxies=proxies,
            )
            if response.status_code != 200:
                print("换代理也不得行")
                raise TypeError
        except TypeError:
    # finally:
            print("换个url")
            url = urls_template["1344-1683"].format(docID=docID)
            response = requests.get(
                url,
                cookies=cookies,
                headers=headers,
                # proxies=proxies,
            )

    html_content = json.loads(response.text)["data"]["docClob"]
    html_content = html.unescape(html_content)

    soup = BeautifulSoup(html_content, "html.parser")

    text = soup.get_text(separator="\n", strip=True).replace("\n", " ")

    return text


def main_output_v1():
    dir_path = "punish_cache/爬取结果"
    result = load_pkl_dir(dir_path)
    count = 1
    punish_df = concat_index(result)
    punish_df["docId"] = punish_df["docId"] .astype(int).astype(str)

    idx = load_config("detail_text_cache/config_req.json")["row"]
    while True:

        if idx >= len(punish_df):
            print("All finished")
            break

        try:
            row = punish_df.iloc[idx]
            docId = row["docId"]

            print("Processing:", idx, docId)

            # ========= 你的请求逻辑 =========
            text = get_detail_desc(docId)
            with open(f"detail_text_cache/text/{docId}.txt", "w", encoding="utf-8") as f:
                f.write(text)
            # =================================

            # 成功后保存进度
            with open("detail_text_cache/config_req.json", "w") as f:
                json.dump({"row": idx}, f)

            idx += 1

            time.sleep(0.5)

        except Exception as e:

            print("Error:", e)
            time.sleep(60)



def main_output():
    dir_path = "punish_cache/总局爬取结果"
    result = load_pkl_dir(dir_path)
    count = 1
    punish_df = concat_index(result)
    punish_df["docId"] = punish_df["docId"] .astype(int).astype(str)

    idx = load_config("detail_text_cache_zongju/config_req.json")["row"]
    while True:

        if idx >= len(punish_df):
            print("All finished")
            break

        try:
            row = punish_df.iloc[idx]
            docId = row["docId"]

            print("Processing:", idx, docId)

            # ========= 你的请求逻辑 =========
            text = get_detail_desc(docId)
            with open(f"detail_text_cache_zongju/text/{docId}.txt", "w", encoding="utf-8") as f:
                f.write(text)
            # =================================

            # 成功后保存进度
            with open("detail_text_cache_zongju/config_req.json", "w") as f:
                json.dump({"row": idx}, f)

            idx += 1

            time.sleep(0.5)

        except Exception as e:

            print("Error:", e)
            time.sleep(60)


if __name__ == "__main__":
    main_output()