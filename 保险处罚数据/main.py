import requests
import re,os ,json
from bs4 import BeautifulSoup
import pandas as pd
from config import headers
import time
import pickle
from config import headers,cookies
from config_loader import load_config


memory_dict = load_config()
headers = memory_dict["headers"]
cookies = memory_dict["cookies"]
pagenum = memory_dict["page"]
params = memory_dict["params"]

# params["pageIndex"] = 4


def get_punish_list_v1(pagenum = pagenum):
    """ 目的是根据url抽取每个处罚文件的detail_url """

    while True:
        try:
            brunch_url = f'https://www.nfra.gov.cn/cn/static/data/DocInfo/SelectDocByItemIdAndChild/data_itemId=4293,pageIndex={pagenum},pageSize=18.json'
            response = requests.get(
                brunch_url,
                cookies=cookies,
                headers=headers,
            )
            new_data = json.loads(response.text)['data']['rows']
        # data.append(new_data)
        except:

            params['pageIndex'] = pagenum
            main_url = 'https://www.nfra.gov.cn/cbircweb/DocInfo/SelectDocByItemIdAndChild'
            response = requests.get(
                main_url,
                params=params,
                cookies=cookies,
                headers=headers,
            )
            new_data = json.loads(response.text)['data']['rows']
        with open(f"punish_cache/爬取结果/page{pagenum}.pkl", "wb") as f:  # 注意是 "wb"
            pickle.dump(new_data, f)
        print(f"{pagenum} Done")
        pagenum += 1
        memory_dict['page'] = pagenum
        print(memory_dict)
        with open("punish_cache/config.json", "w", encoding="utf-8") as f:
            json.dump(memory_dict, f, ensure_ascii=False, indent=4)

        time.sleep(1)


def get_punish_list(pagenum = pagenum):
    """ 目的是根据url抽取每个处罚文件的detail_url """

    while True:
        try:
            brunch_url = f'https://www.nfra.gov.cn/cn/static/data/DocInfo/SelectDocByItemIdAndChild/data_itemId=4113,pageIndex={pagenum},pageSize=18.json'
            response = requests.get(
                brunch_url,
                cookies=cookies,
                headers=headers,
            )
            new_data = json.loads(response.text)['data']['rows']
        # data.append(new_data)
        except:

            params['pageIndex'] = pagenum
            main_url = 'https://www.nfra.gov.cn/cbircweb/DocInfo/SelectDocByItemIdAndChild'
            response = requests.get(
                main_url,
                params=params,
                cookies=cookies,
                headers=headers,
            )
            new_data = json.loads(response.text)['data']['rows']
        with open(f"punish_cache/总局爬取结果/page{pagenum}.pkl", "wb") as f:  # 注意是 "wb"
            pickle.dump(new_data, f)
        print(f"{pagenum} Done")
        pagenum += 1
        memory_dict['page'] = pagenum
        print(memory_dict)
        with open("punish_cache/config.json", "w", encoding="utf-8") as f:
            json.dump(memory_dict, f, ensure_ascii=False, indent=4)

        time.sleep(1)




if __name__ == '__main__':
    get_punish_list()




