import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from summarize import grouped_punish
from matplotlib.ticker import PercentFormatter
from matplotlib import rcParams
# 设置中文字体为宋体
rcParams['font.sans-serif'] = ['SimSun']  # 设置字体为宋体
rcParams['axes.unicode_minus'] = False   # 解决负号显示问题

from matplotlib.colors import LinearSegmentedColormap

# 自定义配色（庄重风）
colors = [
    "#fff5f0",  # 极浅
    "#fcbba1",
    "#fb6a4a",
    "#cb181d",
    "#67000d"   # 🔥 深酒红
]


def plot_violation_heatmap(df, violation_type=None):
    """
    绘制处罚比例热力图

    参数：
    - df: 你的宽表数据
    - violation_type: 指定某一个违规类型（可选）
    """

    # ========= 1. 可选筛选 =========
    if violation_type:
        df = df[df["命中违规类型"] == violation_type]

    # ========= 2. 只保留比例列 =========
    ratio_cols = [col for col in df.columns if col.endswith("_比例")]

    # ========= 3. reshape（关键步骤） =========
    df_melt = df.melt(
        id_vars=["year", "命中违规类型"],
        value_vars=ratio_cols,
        var_name="处罚类型",
        value_name="比例"
    )

    # 清理列名
    df_melt["处罚类型"] = df_melt["处罚类型"].str.replace("_比例", "")

    # ========= 4. 透视成热力图格式 =========
    pivot = df_melt.pivot_table(
        index="处罚类型",
        columns="year",
        values="比例"
    )

    # ========= 5. 画图 =========
    plt.figure(figsize=(14, 5))

    custom_cmap = LinearSegmentedColormap.from_list("custom_red", colors)

    sns.heatmap(
        pivot,
        annot=True,
        fmt=".2f",
        cmap=custom_cmap,
        linewidths=0.5,
        cbar_kws={"label": "比例"}
    )

    plt.title(f"处罚比例热力图 - {violation_type if violation_type else '全部'}")
    plt.xlabel("年份")
    plt.ylabel("处罚类型")
    plt.savefig("punish_type_rate.png", dpi=1600)

    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    plot_violation_heatmap(grouped_punish)
