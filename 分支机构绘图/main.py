import os
import re
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
from matplotlib import font_manager
import matplotlib.patches as mpatches

# =========================
# 1. 路径配置
# =========================

EXCEL_PATH = "DATA/企业信息.xlsx"
SHP_PATH = "SHP/City.shp"
OUTPUT_DIR = "output"
# OUTPUT_PNG = os.path.join(OUTPUT_DIR, "insurance_branch_heatmap_county.png")
OUTPUT_PNG = os.path.join(OUTPUT_DIR, "insurance_branch_heatmap_city.png")
OUTPUT_UNMATCHED = os.path.join(OUTPUT_DIR, "unmatched_regions.xlsx")
OUTPUT_MERGED = os.path.join(OUTPUT_DIR, "merged_map_data.xlsx")
os.makedirs(OUTPUT_DIR, exist_ok=True)


# =========================================================
# 1. 中文字体设置
# =========================================================

def set_chinese_font():
    candidate_fonts = [
        "SimHei",
        "Microsoft YaHei",
        "Microsoft YaHei UI",
        "PingFang SC",
        "Heiti SC",
        "STHeiti",
        "Arial Unicode MS",
        "Noto Sans CJK SC",
        "WenQuanYi Micro Hei",
    ]

    available_fonts = {f.name for f in font_manager.fontManager.ttflist}

    for font in candidate_fonts:
        if font in available_fonts:
            plt.rcParams["font.sans-serif"] = [font]
            plt.rcParams["axes.unicode_minus"] = False
            print(f"已使用中文字体：{font}")
            return

    print("警告：未找到常见中文字体，图中中文可能乱码。")


set_chinese_font()


# =========================================================
# 2. 名称清洗与匹配 key
# =========================================================

# 直辖市
MUNICIPALITIES = {"北京市", "上海市", "天津市", "重庆市"}


def normalize_region_name(name):
    """
    行政区名称标准化。

    示例：
    广东省 -> 广东
    深圳市 -> 深圳
    北京市 -> 北京
    广西壮族自治区 -> 广西
    新疆维吾尔自治区 -> 新疆
    """
    if pd.isna(name):
        return ""

    name = str(name).strip()
    name = re.sub(r"\s+", "", name)

    replacements = {
        "壮族自治区": "",
        "维吾尔自治区": "",
        "回族自治区": "",
        "自治区": "",
        "特别行政区": "",
        "省": "",
        "市": "",
    }

    for old, new in replacements.items():
        name = name.replace(old, new)

    return name


def build_xlsx_map_key(province, city):
    """
    Excel 数据侧匹配规则：

    普通省份：
        所属省份 + 所属城市
        例如：广东省 + 深圳市 -> 广东_深圳

    直辖市：
        只用所属省份
        例如：北京市 + 北京市 -> 北京
    """
    province_raw = str(province).strip()
    province_n = normalize_region_name(province)

    if province_raw in MUNICIPALITIES:
        return province_n

    city_n = normalize_region_name(city)
    return province_n + "_" + city_n


def build_shp_map_key(province, city):
    """
    shp 数据侧匹配规则：

    普通省份：
        pr_name + ct_name
        例如：广东省 + 深圳市 -> 广东_深圳

    直辖市：
        只用 pr_name，忽略 ct_name
        例如：北京市 + 北京城区 -> 北京
    """
    province_raw = str(province).strip()
    province_n = normalize_region_name(province)

    if province_raw in MUNICIPALITIES:
        return province_n

    city_n = normalize_region_name(city)
    return province_n + "_" + city_n


# =========================================================
# 3. 读取 Excel 分支机构数据
# =========================================================

print("=" * 60)
print("开始读取 Excel 数据")

df = pd.read_excel(EXCEL_PATH)

required_cols = ["所属省份", "所属城市"]
missing_cols = [col for col in required_cols if col not in df.columns]

if missing_cols:
    raise ValueError(f"Excel 缺少必要字段：{missing_cols}")

df = df.dropna(subset=required_cols).copy()

df["map_key"] = df.apply(
    lambda row: build_xlsx_map_key(
        row["所属省份"],
        row["所属城市"],
    ),
    axis=1,
)

branch_count = (
    df.groupby("map_key")
    .size()
    .reset_index(name="branch_count")
)

print("Excel 数据行数：", len(df))
print("统计后区域数量：", len(branch_count))
print("Excel 匹配 key 示例：")
print(branch_count.head(20))


# =========================================================
# 4. 读取 shp
# =========================================================

print("=" * 60)
print("开始读取 shp 数据")

try:
    gdf = gpd.read_file(SHP_PATH, encoding="utf-8")
except Exception as e_utf8:
    print("utf-8 读取失败，尝试 gbk。错误信息：")
    print(e_utf8)
    gdf = gpd.read_file(SHP_PATH, encoding="gbk")

print("shp 读取成功")
print("shp 字段：")
print(gdf.columns.tolist())

SHP_PROVINCE_COL = "pr_name"
SHP_CITY_COL = "ct_name"

for col in [SHP_PROVINCE_COL, SHP_CITY_COL]:
    if col not in gdf.columns:
        raise ValueError(
            f"shp 中找不到字段：{col}。当前字段为：{gdf.columns.tolist()}"
        )

# 修复可能存在的无效几何
gdf["geometry"] = gdf["geometry"].buffer(0)

gdf["map_key"] = gdf.apply(
    lambda row: build_shp_map_key(
        row[SHP_PROVINCE_COL],
        row[SHP_CITY_COL],
    ),
    axis=1,
)

print("shp 匹配 key 示例：")
print(gdf[[SHP_PROVINCE_COL, SHP_CITY_COL, "map_key"]].head(30))


# =========================================================
# 5. 合并统计数据与 shp
# =========================================================

print("=" * 60)
print("开始合并 Excel 统计数据与 shp")

map_gdf = gdf.merge(branch_count, on="map_key", how="left")

# 没有分支机构的区域填 0
map_gdf["branch_count"] = map_gdf["branch_count"].fillna(0).astype(int)

matched_count = branch_count["map_key"].isin(gdf["map_key"]).sum()
total_count = len(branch_count)

print(f"可匹配区域数量：{matched_count} / {total_count}")

if total_count > 0:
    print(f"匹配率：{matched_count / total_count:.2%}")

# 导出未匹配区域
unmatched = branch_count[~branch_count["map_key"].isin(gdf["map_key"])].copy()

if not unmatched.empty:
    unmatched.to_excel(OUTPUT_UNMATCHED, index=False)
    print(f"存在 {len(unmatched)} 个未匹配区域，已导出：{OUTPUT_UNMATCHED}")
    print("未匹配区域示例：")
    print(unmatched.head(50))
else:
    print("所有区域均匹配成功。")

# 导出合并后的非几何属性数据，方便检查
export_cols = [
    SHP_PROVINCE_COL,
    SHP_CITY_COL,
    "map_key",
    "branch_count",
]

map_gdf[export_cols].to_excel(OUTPUT_MERGED, index=False)
print(f"合并结果属性表已导出：{OUTPUT_MERGED}")


# =========================================================
# 6. 绘制热力图
# =========================================================

print("=" * 60)
print("开始绘制热力图")

fig, ax = plt.subplots(figsize=(16, 13))

# 6.1 先画所有区域为白色
# 表示 0 或无分支机构
map_gdf.plot(
    ax=ax,
    color="white",
    edgecolor="#999999",
    linewidth=0.12,
)

# 6.2 只对有分支机构的区域进行颜色分级
positive_gdf = map_gdf[map_gdf["branch_count"] > 0].copy()

if positive_gdf.empty:
    print("警告：没有任何 branch_count > 0 的区域，地图将全部为白色。")
else:
    unique_positive_values = positive_gdf["branch_count"].nunique()

    # 分组更细：最多 12 组
    # 如果唯一值少于 12，就按唯一值数量分组
    k = min(12, unique_positive_values)

    # 防止 k 小于 2 时 mapclassify 报错
    if k >= 2:
        positive_gdf.plot(
            column="branch_count",
            ax=ax,
            cmap="OrRd",
            linewidth=0.12,
            edgecolor="#999999",
            legend=True,
            scheme="NaturalBreaks",
            k=k,
            legend_kwds={
                "title": "分支机构数量",
                "loc": "lower left",
                "fontsize": 8,
                "title_fontsize": 9,
            },
        )
    else:
        # 如果所有有分支机构区域数量都一样，则不使用 scheme
        positive_gdf.plot(
            column="branch_count",
            ax=ax,
            cmap="OrRd",
            linewidth=0.12,
            edgecolor="#999999",
            legend=True,
            legend_kwds={
                "label": "分支机构数量",
                "shrink": 0.65,
            },
        )

# 6.3 添加“无分支机构”白色图例
no_branch_patch = mpatches.Patch(
    facecolor="white",
    edgecolor="#999999",
    label="0，无分支机构",
)

legend = ax.get_legend()

if legend is not None:
    handles = getattr(legend, "legend_handles", None)

    if handles is None:
        handles = legend.legendHandles

    labels = [text.get_text() for text in legend.get_texts()]

    handles = [no_branch_patch] + list(handles)
    labels = ["0，无分支机构"] + labels

    ax.legend(
        handles,
        labels,
        title="分支机构数量",
        loc="lower left",
        fontsize=8,
        bbox_to_anchor=(0.08, 0.18),
        title_fontsize=9,
        frameon=True,
    )
else:
    ax.legend(
        handles=[no_branch_patch],
        title="分支机构数量",
        loc="lower left",
        fontsize=8,
        title_fontsize=9,
        frameon=True,
    )

# ax.set_title(
#     "中国保险公司分支机构城市级分布热力图",
#     fontsize=20,
#     pad=20,
# )

ax.axis("off")
ax.axis("off")
ax.set_aspect("equal")

plt.subplots_adjust(left=0, right=1, top=1, bottom=0)
# plt.tight_layout()
minx, miny, maxx, maxy = map_gdf.total_bounds

ax.set_xlim(minx, maxx)
ax.set_ylim(18, maxy)
plt.savefig(OUTPUT_PNG, dpi=300, bbox_inches="tight",pad_inches=0.01)
plt.show()

print(f"热力图已保存：{OUTPUT_PNG}")
print("全部完成")