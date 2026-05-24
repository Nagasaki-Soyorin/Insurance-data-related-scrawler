import pandas as pd
import json
import os, re

def count_penalty_types_by_region_year(
    df,
    json_path='类型统计/type_dict.json',
    region_col='docSource',
    year_col='year',
    text_col='主要违法违规行为',
    output_dir='类型统计'
):
    """
     统计处罚类型，并列示未匹配记录
     """

    with open(json_path, 'r', encoding='utf-8') as f:
        merge_dict = json.load(f)

    df = df.copy()
    df[text_col] = df[text_col].fillna('').astype(str)

    type_cols = []

    # 每类生成命中指标
    for penalty_type, keywords in merge_dict.items():
        pattern = '|'.join(
            re.escape(k) for k in keywords
        )

        df[penalty_type] = (
            df[text_col]
            .str.contains(pattern, regex=True, na=False)
            .astype(int)
        )

        type_cols.append(penalty_type)

    # -------- 未匹配记录 --------
    df['matched_any'] = df[type_cols].sum(axis=1)

    unmatched = df.loc[
        (df['matched_any'] == 0) &
        (df['主要违法违规行为'].notna()) &
        (df['主要违法违规行为'].str.strip() != '')
        ].copy()

    # -------- region-year统计 --------
    result_wide = (
        df.groupby([region_col, year_col])[type_cols]
        .sum()
        .reset_index()
    )

    result_long = result_wide.melt(
        id_vars=[region_col, year_col],
        var_name='type',
        value_name='count'
    )

    # -------- 导出 --------
    os.makedirs(output_dir, exist_ok=True)

    stat_path = os.path.join(
        output_dir,
        '处罚类型统计_type_region_year.csv'
    )

    unmatched_path = os.path.join(
        output_dir,
        '未匹配处罚记录.csv'
    )

    result_long.to_csv(
        stat_path,
        index=False,
        encoding='utf-8-sig'
    )

    unmatched.to_csv(
        unmatched_path,
        index=False,
        encoding='utf-8-sig'
    )

    print(f'已导出统计: {stat_path}')
    print(f'未匹配记录 {len(unmatched)} 条: {unmatched_path}')

    return result_long, unmatched


def add_penalty_type_columns(
    df,
    json_path='类型统计/type_dict.json',
    region_col='docSource',
    year_col='year',
    text_col='主要违法违规行为',
    output_dir='类型统计'
):
    """
    给原df新增处罚类型0/1列，不做聚合
    同时导出未匹配记录
    """

    with open(json_path,'r',encoding='utf-8') as f:
        merge_dict = json.load(f)

    df = df.copy()
    df[text_col] = df[text_col].fillna('').astype(str)

    type_cols=[]

    # 新增0/1列
    for penalty_type, keywords in merge_dict.items():

        pattern='|'.join(
            re.escape(k) for k in keywords
        )

        df[penalty_type] = (
            df[text_col]
            .str.contains(pattern,regex=True,na=False)
            .astype(int)
        )

        type_cols.append(penalty_type)


    # 是否完全未匹配
    df['matched_any']=df[type_cols].sum(axis=1)

    unmatched=df.loc[
        (df['matched_any']==0) &
        (df[text_col].str.strip()!='')
    ].copy()


    os.makedirs(output_dir,exist_ok=True)

    unmatched.to_csv(
        os.path.join(
            output_dir,
            '未匹配处罚记录.csv'
        ),
        index=False,
        encoding='utf-8-sig'
    )

    print(f'新增 {len(type_cols)} 个处罚类型列')
    print(f'未匹配记录 {len(unmatched)} 条')

    return df


if __name__ == '__main__':
    df = pd.read_csv("地方机构处罚数据_带region.csv")
    res, unmatched = count_penalty_types_by_region_year(
        df,

    )

    ret = add_penalty_type_columns(df)

    new = ret[ret["资产端"] != 0]


    ret.to_csv("地方机构处罚数据_region+type.csv")
    print("Done")

    unmatched.to_csv("temp_unmatched.csv")