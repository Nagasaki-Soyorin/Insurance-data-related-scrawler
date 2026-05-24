import pandas as pd
import numpy as np
import re
import json
from data_extract import extract_fine_amount
# ===== 分类规则（可扩展）=====
VIOLATION_PATTERNS = {
    "未按照规定使用经批准或备案的保险条款、保险费率": [
        r"未按照规定使用经批准或者备案的保险条款",
        r"未按照规定使用经批准的保险条款",
        r"未按照规定使用经备案的保险",
        r"未按照规定使用经",

    ],

    "产品内容": [
        r"损害社会公共利益",
        r"显失公平",
        r"条款设计或者费率厘定不当",
    ],

    "虚假材料": [
        r"报送审批、备案",
        r"报送法律责任人备案",
    ],
    "产品停用": [
            r"停止使用",
            r"停用",
            # r"报送法律责任人备案",
        ],

    # "编制或者提供虚假": [
    #     r"编制.*?虚假",
    #     r"提供.*?虚假",
    #     r"虚假材料",
    #     r"虚假报告",
    #     r"虚假资料",
    # ],

    "法律责任人": [
        r"法律责任人",
    ]
}

keyword_dict = {
    "吊销业务许可证": ["吊销业务许可证", "业务许可证","吊销"],
    "罚款": ["罚款", "罚金"],
    "责令改正": ["责令整改","责令改正", "限期整改"],
    "限制业务范围": ["业务范围","停止接受新业务",]
}
# ===== 核心函数 =====
def classify_violation(text):
    if not isinstance(text, str):
        return json.dumps([])  # 返回空列表JSON

    text = text.strip()

    result = set()

    for label, patterns in VIOLATION_PATTERNS.items():
        for p in patterns:
            if re.search(p, text):
                result.add(label)
                break  # 一个类别命中一次即可





    return json.dumps(list(result), ensure_ascii=False)


import re
import pandas as pd
import numpy as np


def filter_violation_rows(df, patterns_dict, column="主要违法违规行为", return_labels=True ,filtered = True):
    """
    从 df 中筛选出符合 VIOLATION_PATTERNS 的行

    参数：
    - df: 原始 DataFrame
    - patterns_dict: 规则字典（VIOLATION_PATTERNS）
    - column: 要匹配的列
    - return_labels: 是否返回命中的类别

    返回：
    - DataFrame（筛选后的）
    """

    def match_labels(text):
        if not isinstance(text, str):
            return []

        text = text.strip()
        labels = set()

        for label, patterns in patterns_dict.items():
            for p in patterns:
                if re.search(p, text):
                    labels.add(label)
                    break
        # return list(labels)
        if len(list(labels)) > 0:
            return list(labels)[0]
        else:
            return ""

    # 计算每一行命中的标签
    labels_series = df[column].apply(match_labels)
    if filtered:
        # 筛选：至少命中一个
        mask = labels_series.apply(lambda x: len(x) > 0)

        result_df = df[mask].copy()

        if return_labels:
            result_df["命中违规类型"] = labels_series[mask]

        return result_df
    else:
        mask = labels_series.apply(
            lambda x:"不存在" if isinstance(x, list) and len(x) == 0 else x
        )
        df["命中违规类型"] = mask
        return df
    # return df

def data_classify(df ):

    """首先只保留保险  """
    df = df[df["当事公司名称1"].str.contains("保险")]

    return df


def compute_total_fine(df,
                       col_company="公司受行政处罚内容",
                       col_person="个人受行政处罚内容"):
    """
    计算公司 + 个人罚款金额（NaN 按 0 处理）

    会新增三列：
    - 罚款金额_公司_元
    - 罚款金额_个人_元
    - 罚款金额_元（总额）
    """

    # 计算两列
    df["罚款金额_公司_元"] = df[col_company].apply(extract_fine_amount)
    df["罚款金额_个人_元"] = df[col_person].apply(extract_fine_amount)

    # NaN → 0 再相加
    df["罚款金额_元"] = (
            df["罚款金额_公司_元"].fillna(0) +
            df["罚款金额_个人_元"].fillna(0)
    )

    return df


def export_violation_stats(df, output_path="违规统计.xlsx"):
    """负责导出"""

    # ===== 2. 分组统计 =====
    df_sum = df.groupby(["命中违规类型","year"])["罚款金额_元"].sum().reset_index()
    df_mean = df.groupby(["命中违规类型","year"])["罚款金额_元"].mean().reset_index()

    # ===== 3. 写入 Excel（两个 sheet）=====
    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        df_sum.to_excel(writer, sheet_name="罚款总和", index=False)
        df_mean.to_excel(writer, sheet_name="罚款均值", index=False)

    return df_sum, df_mean


import pandas as pd


def export_keyword_ratio_stats_v1(
        df: pd.DataFrame,
        keyword_dict: dict,
        output_path: str = "关键词统计.xlsx",
        explode_col: str = "命中违规类型",
        year_col: str = "year",
        text_cols: list = ["公司受行政处罚内容", "个人受行政处罚内容"]
):
    """
    统计每年+违规类型下，不同关键词的命中比例

    参数：
    - df: 数据源
    - keyword_dict: {key: [关键词1, 关键词2, ...]}
    - output_path: 输出Excel路径
    - explode_col: 多标签列（如违规类型）
    - year_col: 年份列
    - text_cols: 要搜索的文本列（多个）
    """

    df = df.copy()

    # ========= 1. 预处理 =========

    # 处理违规类型 list
    if df[explode_col].apply(lambda x: isinstance(x, list)).any():
        df = df.explode(explode_col)

    # 文本列统一转字符串
    for col in text_cols:
        df[col] = df[col].fillna("").astype(str)

    # 合并文本列（方便统一匹配）
    df["_合并文本"] = df[text_cols].agg(" ".join, axis=1)

    # ========= 2. 构造关键词命中列 =========

    for key, kw_list in keyword_dict.items():
        pattern = "|".join(kw_list)  # 正则 OR

        df[key] = df["_合并文本"].str.contains(pattern, regex=True)

    # ========= 3. 分组统计 =========

    result_list = []

    for key in keyword_dict.keys():
        df_stat = (
            df.groupby([explode_col, year_col])[key]
            .agg(
                总数="count",
                命中数="sum",
                比例="mean"
            )
            .reset_index()
        )
        df_stat["关键词"] = key
        result_list.append(df_stat)

    df_all = pd.concat(result_list, ignore_index=True)

    # ========= 4. 输出 Excel =========

    with pd.ExcelWriter(output_path) as writer:

        # 汇总表
        df_all.to_excel(writer, sheet_name="汇总", index=False)

        # 每个关键词一个 sheet
        for key in keyword_dict.keys():
            df_key = df_all[df_all["关键词"] == key]
            df_key.to_excel(writer, sheet_name=key[:30], index=False)  # sheet名最长31

    print(f"✅ 已输出到: {output_path}")


import pandas as pd
import re


def export_keyword_ratio_wide(
        df: pd.DataFrame,
        keyword_dict: dict,
        output_path: str = "关键词统计_宽表.xlsx",
        explode_col: str = "命中违规类型",
        year_col: str = "year",
        text_cols: list = ["公司受行政处罚内容", "个人受行政处罚内容"]
):
    """
    统计每年+违规类型下，各关键词命中比例（宽表输出）

    参数：
    - df: 数据源
    - keyword_dict: {key: [关键词1, 关键词2, ...]}
    - output_path: 输出Excel路径
    """

    df = df.copy()

    # ========= 1. 预处理 =========

    # 处理 list 类型违规标签
    if df[explode_col].apply(lambda x: isinstance(x, list)).any():
        df = df.explode(explode_col)

    # 文本列处理
    for col in text_cols:
        df[col] = df[col].fillna("").astype(str)

    # 合并文本
    df["_合并文本"] = df[text_cols].agg(" ".join, axis=1)

    # ========= 2. 构造命中列 =========

    for key, kw_list in keyword_dict.items():
        # 防止正则误伤（专业写法）
        pattern = "|".join(map(re.escape, kw_list))

        df[key] = df["_合并文本"].str.contains(pattern, regex=True, na=False)

    # ========= 3. 分组统计 =========

    agg_dict = {
        key: "mean" for key in keyword_dict.keys()
    }
    agg_dict.update({
        "_合并文本": "count"  # 用来统计总数
    })

    df_grouped = (
        df.groupby([explode_col, year_col])
        .agg(agg_dict)
        .reset_index()
        .rename(columns={"_合并文本": "总数"})
    )

    # ========= 4. 列名优化 =========

    rename_dict = {
        key: f"{key}_比例" for key in keyword_dict.keys()
    }
    df_grouped = df_grouped.rename(columns=rename_dict)

    # ========= 5. 输出 =========

    df_grouped.to_excel(output_path, index=False)

    print(f"✅ 已输出（宽表）: {output_path}")

    return df_grouped
# ===== 应用 =====

df_local_gov = data_classify(pd.read_csv(r"E:\VScode\VScode_programme\保险处罚数据\终版金监局地方机构处罚数据.csv",))

# df_local_gov["违规行为分类"] = df_local_gov["主要违法违规行为"].apply(classify_violation)

items_punish_local = filter_violation_rows(df_local_gov, VIOLATION_PATTERNS,
                                           filtered = False).reset_index(drop=True)


df_local_gov = compute_total_fine(df_local_gov)
items_punish_local =  compute_total_fine(items_punish_local)
# items_punish_local[["个人受行政处罚内容","","",]].to_csv()



df_central_gov = data_classify(pd.read_csv(r"E:\VScode\VScode_programme\保险处罚数据\终版金监局中央机构处罚数据.csv",))
# df_central_gov.to_excel(r"E:\VScode\VScode_programme\保险处罚数据\终版金监局中央机构处罚数据.xlsx",)
items_punish_central = filter_violation_rows(df_central_gov, VIOLATION_PATTERNS, filtered = False).reset_index(drop=True)
items_punish_central=  compute_total_fine(items_punish_central)


items_punish = pd.concat([items_punish_local, items_punish_central], axis=0)
items_show = items_punish[~items_punish["命中违规类型"].isna()][["命中违规类型","罚款金额_元"]]
grouped_punish = export_keyword_ratio_wide(items_punish, keyword_dict)
export_violation_stats(items_punish, output_path="违规统计.xlsx")
grouped_punish = grouped_punish[grouped_punish["命中违规类型"] == "未按照规定使用经批准或备案的保险条款、保险费率"]


#  让我们尝试画个热力图
import seaborn as sns
import matplotlib.pyplot as plt

def plot_heatmap(df, value_col, title="处罚比例热力图"):
    pivot = df.pivot_table(
        index="命中违规类型",
        columns="year",
        values=value_col
    )

    plt.figure(figsize=(10, 6))
    sns.heatmap(pivot, annot=True, fmt=".2f")
    plt.title(title)
    plt.savefig("punish_type_rate.png", dpi = 1600)
    plt.show()


# plot_heatmap(grouped_punish, )





# output = []
#
# for idx, row in df_local_gov.iterrows():
#     text = row.get("主要违法违规行为", "")
#
#     labels = json.loads(classify_violation(text))  # 转回 list
#     if labels != []:
#         # output.extend(labels)
#         output.append({
#             "id": idx,
#             "违规行为分类": labels
#         })
#
# # 写入 JSON
# with open("violation_result.json", "w", encoding="utf-8") as f:
#     json.dump(output, f, ensure_ascii=False, indent=2)

print("Done")