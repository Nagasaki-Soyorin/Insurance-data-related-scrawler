import pandas as pd

def merge_on_docid_with_check(df1: pd.DataFrame, df2: pd.DataFrame, how="left") -> pd.DataFrame:
    """
    按 docId 合并两个 DataFrame，并在合并前检查 docId 是否唯一

    参数：
    - df1, df2: 两个 DataFrame
    - how: 合并方式（inner / left / right / outer）

    返回：
    - 合并后的 DataFrame
    """

    # 1️⃣ 检查字段是否存在
    if "docId" not in df1.columns:
        raise ValueError("df1 中不存在 docId 字段")
    if "docId" not in df2.columns:
        raise ValueError("df2 中不存在 docId 字段")

    # 2️⃣ 检查唯一性
    dup1 = df1["docId"][df1["docId"].duplicated()]
    dup2 = df2["docId"][df2["docId"].duplicated()]

    # if not dup1.empty:
    #     raise ValueError(f"df1 中 docId 不唯一，重复值示例: {dup1.unique()[:5]}")

    if not dup2.empty:
        raise ValueError(f"df2 中 docId 不唯一，重复值示例: {dup2.unique()[:5]}")

    print("✅ docId 在两个 DataFrame 中均唯一，可以安全合并")

    # 3️⃣ 合并
    merged_df = pd.merge(df1, df2, on="docId", how=how, suffixes=("_left", "_right"))

    print(f"✅ 合并完成，结果行数: {len(merged_df)}")

    return merged_df


# 关键词
def filter_insurance(
        df: pd.DataFrame,
        keywords = ["保险", "人寿", "寿险", "财险", "再保险", "财产保险","养老","健康","投保","保单"],
        cols = ["当事公司名称1", "所属公司", "主要违法违规行为"]
    ):


    # 构造正则表达式
    pattern = "|".join(keywords)

    # 需要筛选的列


    # 对每一列做 contains，然后按行合并（任意一列满足即可）
    mask = df[cols].apply(lambda col: col.astype(str).str.contains(pattern, na=False))

    # 只要任意一列匹配即可
    new_df = df[mask.any(axis=1)]

    return new_df
if __name__ == "__main__":
    df1 = pd.read_csv("终版金监局地方机构处罚数据.csv")
    df2 = pd.read_csv("output.csv")
    df = merge_on_docid_with_check(df1, df2)
    new_df = filter_insurance(df)
    new_df.to_csv("地方机构处罚数据_带region.csv", index=False, encoding="utf-8-sig")
    print("done")