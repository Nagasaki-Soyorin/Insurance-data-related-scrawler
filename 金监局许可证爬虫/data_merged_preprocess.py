import pandas as pd
import numpy as np
import openpyxl
import json, os , re

import os
import pandas as pd


def load_csvs_to_dict(folder_path):
    """
    读取指定目录下所有CSV文件，返回 dict
    key = 文件名（不含扩展名）
    value = 对应的 DataFrame
    """
    data_dict = {}

    for file in os.listdir(folder_path):
        if file.endswith(".csv"):
            file_path = os.path.join(folder_path, file)
            df = pd.read_csv(file_path)

            key = os.path.splitext(file)[0]
            data_dict[key] = df

    return data_dict


def concat_dict_to_df(data_dict):
    """
    将 dict 中的 DataFrame 纵向合并
    并添加一列标识来源（key）
    """
    df_list = []

    for key, df in data_dict.items():
        df_copy = df.copy()
        df_copy["source"] = key  # 可选：标记来源
        df_list.append(df_copy)

    merged_df = pd.concat(df_list, axis=0, ignore_index=True)
    return merged_df

def main_merge(folder = "./output"):
    data_dict = load_csvs_to_dict(folder)

    # 2. 合并
    merged_df = concat_dict_to_df(data_dict).drop_duplicates()

    cols_to_check = merged_df.columns.difference(['source', 'colIndex'])

    merged_df = merged_df.drop_duplicates(subset=cols_to_check, keep='first')


    merged_df.to_csv("index.csv", index=False)

    return merged_df
if __name__ == "__main__":

    folder = "./output"

    # 1. 读取
    all_ins = main_merge()
    # data_dict = load_csvs_to_dict(folder)
    #
    # # 2. 合并
    # merged_df = concat_dict_to_df(data_dict)
    #
    # merged_df.to_csv("index.csv", index=False)
    print(all_ins.head())