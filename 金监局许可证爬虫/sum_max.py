import pandas as pd

import pandas as pd

def make_fine_panel_dfs(
    df,
    company_col="公司名称",
    year_col="year",
    month_col="month",   # 新增
    fine_col="公司总罚款金额_元",
    single_fine_col="公司总罚款金额_元",
    region_col="docSource",
    threshold=1_000_000
):
    df = df.copy()

    # =========================
    # 构造 fiscal_year（2月→次年1月）
    # =========================
    df["fiscal_year"] = df[year_col]
    df.loc[df[month_col] == 1, "fiscal_year"] -= 1
    df.loc[df[month_col] == 2, "fiscal_year"] -= 1
    # =========================
    # 公司-year
    # =========================
    company_year_df = (
        df.groupby([company_col, "fiscal_year"], as_index=False)
        .agg(
            total_fine=(fine_col, "sum"),
            max_single_fine=(single_fine_col, "max")
        )
        .sort_values([company_col, "fiscal_year"])
    )

    company_year_df["prev_year_total_fine"] = (
        company_year_df
        .groupby(company_col)["total_fine"]
        .shift(1)
        .fillna(0)
    )

    company_year_df["dense_fine"] = (
        company_year_df["prev_year_total_fine"] > threshold
    ).astype(int)

    company_year_df["great_fine"] = (
        company_year_df["max_single_fine"] > threshold
    ).astype(int)

    # =========================
    # 公司-year-region
    # =========================
    company_year_region_df = (
        df.groupby([company_col, "fiscal_year", region_col], as_index=False)
        .agg(
            total_fine=(fine_col, "sum"),
            max_single_fine=(single_fine_col, "max")
        )
        .sort_values([company_col, region_col, "fiscal_year"])
    )

    company_year_region_df["prev_year_total_fine"] = (
        company_year_region_df
        .groupby([company_col, region_col])["total_fine"]
        .shift(1)
        .fillna(0)
    )

    company_year_region_df["dense_fine"] = (
        company_year_region_df["prev_year_total_fine"] > threshold
    ).astype(int)

    company_year_region_df["great_fine"] = (
        company_year_region_df["max_single_fine"] > threshold
    ).astype(int)

    return company_year_df, company_year_region_df