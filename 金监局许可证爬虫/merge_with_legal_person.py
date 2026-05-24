import pandas as pd
import sys
import os,json
from config import fine_path, target_path
from sum_max import make_fine_panel_dfs
os.system("chcp 65001")
sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')

def match_longest_value_fast(
    df_left,
    df_right,
    left_col="公司名称",
    right_col="机构详细信息__机构名称"
):
    """
    right_col 包含 left_col 时匹配；
    若多个匹配，取最长关键词。
    返回：
    matched_df, unmatched_left, unmatched_right
    """

    left = df_left.copy()
    right = df_right.copy()


    left = normalize_brackets(left, col=left_col)
    right = normalize_brackets(right, col=right_col)

    right = replace_by_dict(right,right_col, replace_dict={""})
    # right = replace_by_dict(right)


    left[left_col] = left[left_col].fillna('').astype(str)
    right[right_col] = right[right_col].fillna('').astype(str)

    left = left[left[left_col].str.strip() != ''].copy()

    left = left.reset_index().rename(columns={'index': '_left_index'})
    right = right.reset_index().rename(columns={'index': '_right_index'})

    left['_len'] = left[left_col].str.len()

    left_sorted = left.sort_values(
        '_len',
        ascending=False
    )

    # 关键加速：不在循环里反复 iterrows
    key_list = list(
        zip(
            left_sorted[left_col].tolist(),
            left_sorted['_left_index'].tolist()
        )
    )

    right_texts = right[[right_col, '_right_index']].itertuples(
        index=False,
        name=None
    )

    matches = []
    matched_left_idx = set()
    matched_right_idx = set()

    for text, right_idx in right_texts:
        found = None

        for key, left_idx in key_list:
            if key in text:
                found = left_idx
                matched_left_idx.add(left_idx)
                matched_right_idx.add(right_idx)
                break

        matches.append({
            '_right_index': right_idx,
            '_left_index': found
        })

    match_map = pd.DataFrame(matches)

    matched_df = (
        right
        .merge(match_map, on='_right_index')
        .merge(
            left.drop(columns='_len'),
            on='_left_index',
            how='inner',
            suffixes=('_right', '_left')
        )
    )

    unmatched_left = left[
        ~left['_left_index'].isin(matched_left_idx)
    ].drop(columns='_len')

    unmatched_right = right[
        ~right['_right_index'].isin(matched_right_idx)
    ]

    print(f'匹配成功: {len(matched_df)} 条')
    print(f'第一个df未匹配: {len(unmatched_left)} 条')
    print(f'第二个df未匹配: {len(unmatched_right)} 条')

    return matched_df.reset_index(), unmatched_left.reset_index(), unmatched_right.reset_index()


def unique_company(df, col='公司名称'):
    """
    按公司名称去重，保留第一次出现
    """
    return df.drop_duplicates(
        subset=[col],
        keep='first'
    ).copy()

def normalize_brackets(
    df,
    col='公司名称'
):
    """
    将指定列中的中文括号替换成英文括号
    （ -> (
    ） -> )
    """
    df = df.copy()

    df[col] = (
        df[col]
        .astype(str)
        .str.replace('（', '(', regex=False)
        .str.replace('）', ')', regex=False)
    )

    return df


def replace_by_dict(
    df,
    col,
    replace_dict
):
    """
    按字典映射替换某列取值

    Parameters
    ----------
    df : DataFrame
    col : str
    replace_dict : dict
        {'旧值':'新值'}

    Returns
    -------
    DataFrame
    """
    df = df.copy()

    df[col] = df[col].replace(
        replace_dict
    )

    return df


def aggregate_approved_stock_by_company_year_region(
    matched_df,
    left_col='公司名称',
    region_col='地址_省份',
    approve_date_col='机构详细信息__批准日期',
    start_year=None,
    end_year=None
):
    """
    按 left_col-地区-年份 统计批准后存量次数：
    批准当年及以后每年都计入1，不考虑退出。
    """

    df = matched_df.copy()

    df[approve_date_col] = pd.to_datetime(
        df[approve_date_col],
        errors='coerce'
    )

    df = df[df[approve_date_col].notna()].copy()
    df['_approve_year'] = df[approve_date_col].dt.year

    if start_year is None:
        start_year = int(df['_approve_year'].min())

    if end_year is None:
        end_year = int(pd.Timestamp.today().year)

    years = pd.DataFrame({
        'year': range(start_year, end_year + 1)
    })

    expanded = df.merge(years, how='cross')

    expanded = expanded[
        expanded['year'] >= expanded['_approve_year']
    ].copy()

    result = (
        expanded
        .groupby([left_col, region_col, 'year'], as_index=False)
        .size()
        .rename(columns={'size': '批准后存量次数'})
        .sort_values([left_col, region_col, 'year'])
    )

    return result

def sufficient_df(df1, df2 = None ):
    """为了更充分的合并"""
    # 分别提取唯一公司
    df1_unique = unique_company(df1, col="公司名称")
    df2_unique = unique_company(df2, col="公司全称")

    # 合并成 unique_pairs
    df1_unique = df1_unique.rename(columns={"公司名称": "公司全称"})
    df2_unique = df2_unique.rename(columns={"公司全称": "公司全称"})

    df1_unique = normalize_brackets(df1_unique, col='公司全称')
    df2_unique = normalize_brackets(df2_unique, col='公司全称')
    # 上下合并（union）
    legal_person_df = (
        pd.concat(
            [
                df1_unique[["公司全称"]],
                df2_unique[["公司全称"]],
            ],
            ignore_index=True
        )
        .drop_duplicates()
        .reset_index(drop=True)
    )

    print(f"总唯一公司数: {len(legal_person_df)}")

    print(f"df1 唯一公司数: {len(df1_unique)}")
    print(f"df2 唯一公司数: {len(df2_unique)}")

    # 生成公司全称纯化列作为与其他数据合并的依据
    legal_person_df["公司全称纯化"] = legal_person_df["公司全称"]

    #清理(内容)
    new_df = legal_person_df.copy()
    new_df["公司全称纯化"] = new_df["公司全称"].str.replace(r"\(.*?\)|（.*?）", "", regex=True)
    legal_person_df = pd.concat([legal_person_df, new_df], axis=0).drop_duplicates().reset_index(drop=True)
    # 清理中国前缀
    new_df = legal_person_df.copy()
    new_df["公司全称纯化"] = new_df["公司全称"].str.replace(r"中国", "", regex=True)
    legal_person_df = pd.concat([legal_person_df, new_df], axis=0).drop_duplicates().reset_index(drop=True)

    return legal_person_df

if __name__ == "__main__":
    # legal_person_path = r"D:\研究生课程\26春\保险法律与监管\论文\强监管与险企行为\Data_Analysis\Raw_Data\dta文件\原始数据\firm_year_region.csv"
    print("[Loading]")
    # legal_person_df= pd.read_excel(legal_person_path)
    # legal_person_df = pd.read_csv(legal_person_path)
    # legal_person_df = unique_company(legal_person_df, col = "公司全称")
    print("[Loading]")
    # brunch_admission = pd.read_csv('records_全部许可证（截止20260413）.csv')
    # matched_df,unmatched_left,unmatched_right = match_longest_value_fast(legal_person_df, brunch_admission)
    # print("Done")
    # # matched_df.to_csv("分支机构匹配/成功匹配.csv")
    # # unmatched_left.to_csv("分支机构匹配/未匹配法人.csv")
    # # unmatched_right.to_csv("分支机构匹配/未匹配分支.csv")
    # panel = aggregate_approved_stock_by_company_year_region(
    #     matched_df,
    #     # start_year=2010,
    #     # end_year=2024
    # )

    legal_person_path = r"D:\研究生课程\26春\保险法律与监管\论文\强监管与险企行为\Data_Analysis\Raw_Data\dta文件\原始数据\初清洗.xlsx"
    legal_person_region_path = r"D:\研究生课程\26春\保险法律与监管\论文\强监管与险企行为\Data_Analysis\Raw_Data\dta文件\原始数据\firm_year_region_property.csv"

    print("[Loading df1]")
    df1 = pd.read_excel(legal_person_path)

    print("[Loading df2]")
    df2 = pd.read_csv(legal_person_region_path)

    legal_person_df = sufficient_df(df1, df2 = df2)
    # legal_person_df.loc[len(legal_person_df)] = ["中国平安健康保险股份有限公司", "平安健康保险股份有限公司"]

    # print(f"unique_pairs 数量: {len(unique_pairs)}")

    # panel.to_csv("法人机构分支数量.csv", index=False)
    json_path = os.path.join(fine_path,"类型统计","type_dict.json")
    with open(json_path, 'r', encoding='utf-8') as f:
        merge_dict = json.load(f)



    punish = pd.read_csv(os.path.join(fine_path,"处罚数据_region_type_fine.csv"))
    punish = punish[["当事公司名称1","当事人名称1","docSource",
                     "所属公司","主要违法违规行为","罚款金额_元","公司总罚款金额_元","个人总罚款金额_元"] + list(merge_dict.keys())
                    + ["year","month","day"]
                    ]
    punish = normalize_brackets(punish, col='所属公司')
    matched_df,unmatched_left,unmatched_right = match_longest_value_fast(legal_person_df, punish, left_col = "公司全称纯化",right_col = "所属公司")
    matched_df.to_csv("分支机构匹配/成功匹配.csv")
    unmatched_left.to_csv("分支机构匹配/未匹配法人.csv")
    unmatched_right.to_csv("分支机构匹配/未匹配分支.csv")
    firm_year_fine , firm_year_region_fine = make_fine_panel_dfs(matched_df,company_col="公司全称")

    firm_year_fine.to_csv(os.path.join(target_path,"firm_year_fine.csv"))
    firm_year_region_fine.to_csv(os.path.join(target_path, "firm_year_region_fine.csv"))
    print("Done")