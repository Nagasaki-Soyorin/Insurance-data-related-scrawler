import requests
import re,os ,json
from bs4 import BeautifulSoup
import pandas as pd
from config import headers
import time
import pickle
from config import headers,cookies
from config_loader import load_config

import pickle
from pathlib import Path


def load_pkl_dir(dir_path):
    data_dict = {}

    for pkl_file in Path(dir_path).glob("*.pkl"):
        with open(pkl_file, "rb") as f:
            data_dict[pkl_file.name] = pickle.load(f)

    return data_dict


def concat_index(data):
    dfs = []

    for fname, lst in data.items():
        df = pd.DataFrame(lst)  # list[dict] -> DataFrame
        df["source_file"] = fname  # 可选：保留来源文件
        dfs.append(df)

    df = pd.concat(dfs, ignore_index=True)

    df['publishDate'] = pd.to_datetime(df['publishDate'])

    df['year'] = df['publishDate'].dt.year
    df['month'] = df['publishDate'].dt.month
    df['day'] = df['publishDate'].dt.day

    df = df.sort_values('publishDate', ascending=False)
    df = df.drop_duplicates()

    return df


def get_docID(STR):

    lst = STR.split(r"/" )




    return lst[-1]
    pass



if __name__ == '__main__':
    # dir_path = "punish_cache/爬取结果"
    # result = load_pkl_dir(dir_path)
    #
    # output = concat_index(result)

    a = get_docID("DOC/1250721.doc")
    print(result.keys())  # 查看加载的文件名.coc