# 这份文件是单独为了先爬取核心机构才设置的。只包含csmar中的法人机构
import os
import pandas as pd
from data_merged_preprocess import main_merge
import pickle,json
def load_files_from_dir(
        dir_path: str,
        file_type: str = ".pkl",
        concat: bool = True
):
    """
    读取目录下指定类型文件

    参数：
    - dir_path: 文件夹路径
    - file_type: 文件类型（.pkl / .csv）
    - concat: 是否合并成一个DataFrame

    返回：
    - DataFrame 或 list[DataFrame]
    """
    dfs = []

    for file in os.listdir(dir_path):
        if file.endswith(file_type):
            full_path = os.path.join(dir_path, file)

            if file_type == ".pkl":
                df = pd.read_pickle(full_path)
            elif file_type == ".csv":
                df = pd.read_csv(full_path)
            else:
                continue

            dfs.append(df)

    if concat and dfs:
        return pd.concat(dfs, ignore_index=True)

    return dfs


def get_unique_company_list(
        df: pd.DataFrame,
        col: str = "公司名称",
        sort: bool = False
) -> list:
    """
    提取公司名称唯一值

    参数：
    - df: DataFrame
    - col: 公司名称列名
    - sort: 是否排序

    返回：
    - list
    """
    if col not in df.columns:
        raise KeyError(f"列不存在: {col}")

    series = df[col].dropna().astype(str).str.strip()
    series = series[series != ""]

    unique_list = series.unique().tolist()

    if sort:
        unique_list.sort()

    return unique_list


def get_ids_by_name_list(df, name_list, name_col="fullName", id_col="id"):
    """
    从 df 中筛选 name_col 包含 name_list 任一元素的行，
    返回去重后的 id_col 列（list）

    参数：
    - df: DataFrame
    - name_list: list[str]
    - name_col: 默认 "fullName"
    - id_col: 默认 "id"
    """

    # 1️⃣ 基本检查
    if name_col not in df.columns:
        raise ValueError(f"{name_col} 不在 df 中")
    if id_col not in df.columns:
        raise ValueError(f"{id_col} 不在 df 中")

    # 2️⃣ 防止 NaN 报错
    df[name_col] = df[name_col].fillna("")

    # 3️⃣ 构造匹配条件（包含任意一个关键词）
    # mask = df[name_col].apply(lambda x: any(name in x for name in name_list))

    def normalize_name(s):
        if pd.isna(s):
            return s
        s = str(s)
        s = s.replace('（', '(').replace('）', ')')  # 中文括号转英文括号
        s = ''.join(s.split())  # 去掉所有空格（包括中间空格）
        return s

    # 标准化 name_list
    normalized_name_list = {normalize_name(x) for x in name_list if pd.notna(x)}

    # 标准化 df[name_col] 后做完全匹配
    mask = df[name_col].apply(normalize_name).isin(normalized_name_list)
    # 4️⃣ 筛选 + 去重
    id_list = df.loc[mask, id_col].dropna().drop_duplicates().tolist()


    # 看结果
    index_list = list(df[name_col])
    only_in_index_list= list(set(index_list) - set(normalized_name_list))
    only_in_normalized_name_list = list(set(normalized_name_list) - set(index_list))
    return id_list


if __name__ == "__main__":
    # 获取需要详细爬取的公司名称
    req_path = r"D:\研究生课程\26春\保险法律与监管\数据处理_py\合并v1.xlsx"
    df = pd.read_excel(req_path)
    ins_list = get_unique_company_list(df)

    all_ins = main_merge()
    all_ins.drop_duplicates(inplace=True)

    # 接下来要把list 和 在all_ins fullName 筛选 并保留多次匹配到的，然后用getdata获得结果
    index = pd.read_csv("index.csv")

    ids_list = get_ids_by_name_list(index, ins_list)
    import pickle

    lst = sorted(ids_list)

    with open("list.pkl", "wb") as f:
        pickle.dump(lst, f)
    with open("list.json", "w", encoding="utf-8") as f:
        json.dump(lst, f, ensure_ascii=False)
    print("done")
