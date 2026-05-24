

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd
from bs4 import BeautifulSoup, Tag

from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter

def read_text_file(file_path: Path, encodings: Optional[List[str]] = None) -> str:
    """
    读取文本文件内容，自动尝试多种编码。

    Parameters
    ----------
    file_path : Path
        文件路径。
    encodings : Optional[List[str]]
        尝试的编码列表。默认按常见中文网页编码顺序尝试。

    Returns
    -------
    str
        文件文本内容。

    Raises
    ------
    ValueError
        当所有编码均读取失败时抛出。
    """
    if encodings is None:
        encodings = ["utf-8", "utf-8-sig", "gb18030", "gbk"]

    last_error: Optional[Exception] = None
    for encoding in encodings:
        try:
            return file_path.read_text(encoding=encoding)
        except UnicodeDecodeError as exc:
            last_error = exc

    raise ValueError(f"无法读取文件，编码均失败: {file_path}") from last_error


def normalize_text(text: str) -> str:
    """
    规范化文本，去除首尾空白并压缩内部多余空白。

    Parameters
    ----------
    text : str
        原始文本。

    Returns
    -------
    str
        清洗后的文本。
    """
    if text is None:
        return ""
    return " ".join(text.replace("\xa0", " ").split()).strip()


def get_cell_text(cell: Tag) -> str:
    """
    提取单元格文本并清洗。

    Parameters
    ----------
    cell : Tag
        bs4 的单元格节点。

    Returns
    -------
    str
        单元格文本。
    """
    return normalize_text(cell.get_text(separator=" ", strip=True))


def clean_field_name(field_name: str) -> str:
    """
    清洗字段名，去掉尾部中文/英文冒号。

    Parameters
    ----------
    field_name : str
        原始字段名。

    Returns
    -------
    str
        清洗后的字段名。
    """
    field_name = normalize_text(field_name)
    return field_name.rstrip("：:")


def find_main_table(soup: BeautifulSoup) -> Tag:
    """
    定位目标主表格。

    优先选择包含“机构详细信息”的表格；
    若未找到，则退回到页面中第一个 table。

    Parameters
    ----------
    soup : BeautifulSoup
        HTML soup 对象。

    Returns
    -------
    Tag
        主表格节点。

    Raises
    ------
    ValueError
        页面中找不到任何 table。
    """
    tables = soup.find_all("table")
    if not tables:
        raise ValueError("HTML 中未找到任何 table")

    for table in tables:
        text = normalize_text(table.get_text(" ", strip=True))
        if "机构详细信息" in text:
            return table

    return tables[0]


def is_section_header_row(row: Tag) -> bool:
    """
    判断当前行是否为分段标题行。

    Parameters
    ----------
    row : Tag
        tr 节点。

    Returns
    -------
    bool
        是否为 section 标题行。
    """
    ths = row.find_all("th")
    if not ths:
        return False
    text = normalize_text(row.get_text(" ", strip=True))
    return bool(text)


def parse_section_header(row: Tag) -> str:
    """
    解析分段标题行文字。

    Parameters
    ----------
    row : Tag
        标题 tr 节点。

    Returns
    -------
    str
        分段标题。
    """
    return normalize_text(row.get_text(" ", strip=True))


def is_key_value_row(row: Tag) -> bool:
    """
    判断当前行是否为标准二列键值行。

    Parameters
    ----------
    row : Tag
        tr 节点。

    Returns
    -------
    bool
        是否为键值行。
    """
    cells = row.find_all("td", recursive=False)
    if len(cells) != 2:
        return False

    key = get_cell_text(cells[0])
    value = get_cell_text(cells[1])
    return bool(key) and bool(value)


def parse_key_value_row(row: Tag) -> Tuple[str, str]:
    """
    解析标准二列键值行。

    Parameters
    ----------
    row : Tag
        tr 节点。

    Returns
    -------
    Tuple[str, str]
        (字段名, 字段值)

    Raises
    ------
    ValueError
        行不满足标准键值结构时抛出。
    """
    if not is_key_value_row(row):
        raise ValueError("当前行不是标准二列键值行")

    cells = row.find_all("td", recursive=False)
    key = clean_field_name(get_cell_text(cells[0]))
    value = get_cell_text(cells[1])
    return key, value


def parse_table_sections(table: Tag) -> Dict[str, Dict[str, str]]:
    """
    将主表格解析为按 section 分组的字典。

    Returns
    -------
    Dict[str, Dict[str, str]]
        形如：
        {
            "机构详细信息": {"机构编码": "000011", ...},
            "变更前机构信息": {"流水号": "00000151", ...}
        }
    """
    result: Dict[str, Dict[str, str]] = {}
    current_section = "default"

    for row in table.find_all("tr", recursive=False):
        if is_section_header_row(row):
            current_section = parse_section_header(row)
            result.setdefault(current_section, {})
            continue

        if is_key_value_row(row):
            key, value = parse_key_value_row(row)
            result.setdefault(current_section, {})
            result[current_section][key] = value

    return result


def flatten_sections(
    sections: Dict[str, Dict[str, str]],
    *,
    file_name: Optional[str] = None
) -> Dict[str, str]:
    """
    将 section 嵌套结构展平为单层字典。

    字段命名规则：
    section__字段名

    例如：
    机构详细信息__机构编码
    变更前机构信息__流水号

    Parameters
    ----------
    sections : Dict[str, Dict[str, str]]
        分组后的表格数据。
    file_name : Optional[str]
        文件名，可附加到结果中。

    Returns
    -------
    Dict[str, str]
        展平后的单条记录。
    """
    record: Dict[str, str] = {}

    if file_name is not None:
        record["file_name"] = file_name

    for section_name, fields in sections.items():
        section_name = normalize_text(section_name) or "default"
        for field_name, field_value in fields.items():
            column_name = f"{section_name}__{field_name}"
            record[column_name] = field_value

    return record


def parse_html_text_to_record(html_text: str, *, file_name: Optional[str] = None) -> Dict[str, str]:
    """
    将单个 HTML 文本解析为一条记录。

    Parameters
    ----------
    html_text : str
        HTML 文本。
    file_name : Optional[str]
        文件名。

    Returns
    -------
    Dict[str, str]
        单条记录。
    """
    soup = BeautifulSoup(html_text, "html.parser")
    table = find_main_table(soup)
    sections = parse_table_sections(table)
    return flatten_sections(sections, file_name=file_name)


def iter_txt_files(directory: Path, pattern: str = "*.txt") -> List[Path]:
    """
    获取目录下所有 txt 文件并排序。

    Parameters
    ----------
    directory : Path
        目录路径。
    pattern : str
        文件匹配模式。

    Returns
    -------
    List[Path]
        文件路径列表。

    Raises
    ------
    NotADirectoryError
        directory 不是目录时抛出。
    """
    if not directory.is_dir():
        raise NotADirectoryError(f"不是有效目录: {directory}")

    return sorted(directory.glob(pattern))


def parse_txt_directory_to_df(directory: str | Path) -> pd.DataFrame:
    """
    解析目录内全部 txt 文件，输出 DataFrame。

    Parameters
    ----------
    directory : str | Path
        存放 txt 的目录。

    Returns
    -------
    pd.DataFrame
        每个文件一行的结果表。

    Notes
    -----
    - 某个文件解析失败时，不会中断全局流程；
    - 会额外输出 parse_error 列用于记录失败原因。
    """
    directory = Path(directory)
    files = iter_txt_files(directory)

    records: List[Dict[str, str]] = []

    for file_path in files:
        try:
            html_text = read_text_file(file_path)
            record = parse_html_text_to_record(html_text, file_name=file_path.name)
            record["parse_success"] = True
            record["parse_error"] = ""
        except Exception as exc:
            record = {
                "file_name": file_path.name,
                "parse_success": False,
                "parse_error": str(exc),
            }
        records.append(record)

    df = pd.DataFrame(records)

    # 把基础信息列放前面
    front_cols = [col for col in ["file_name", "parse_success", "parse_error"] if col in df.columns]
    other_cols = [col for col in df.columns if col not in front_cols]
    return df[front_cols + other_cols]

import re

def split_org_address(df, col="机构详细信息__机构住所", prefix="地址_"):
    result = df.copy()

    municipalities = {
        "北京": "北京市",
        "北京市": "北京市",
        "上海": "上海市",
        "上海市": "上海市",
        "天津": "天津市",
        "天津市": "天津市",
        "重庆": "重庆市",
        "重庆市": "重庆市",
        "山东": "山东省",
        "山西": "山西省",
        "四川": "四川省",
        "新疆": "新疆",
    }

    # 计划单列市 -> 省份
    sub_provincial_city_to_province = {
        "大连市": "辽宁省",
        "青岛市": "山东省",
        "宁波市": "浙江省",
        "厦门市": "福建省",
        "深圳市": "广东省",
        "广州市": "广东省",
        "沈阳市": "辽宁省",
        "苏州市": "江苏省",
        "烟台": "山东省",
        "成都": "四川省",
        "濮阳": "河南省",
        "新疆": "新疆",
    }

    province_pat = re.compile(
        r"^(北京市|上海市|天津市|重庆市|"
        r"内蒙古自治区|广西壮族自治区|宁夏回族自治区|新疆维吾尔自治区|西藏自治区|"
        r"香港特别行政区|澳门特别行政区|"
        r"[^省市区县]{2,4}省)"
    )

    city_pat = re.compile(
        r"^([^省市区县旗镇乡村路街号]{2,20}?(?:自治州|地区|盟|市))"
    )

    district_pat = re.compile(
        r"^([^省市区县旗镇乡村路街号]{1,30}?"
        r"(?:自治县|自治旗|市辖区|新区|特区|林区|县|区|旗|市))"
    )

    town_pat = re.compile(
        r"^([^省市区县旗镇乡村路街号]{1,30}?"
        r"(?:街道办事处|街道|镇|乡|民族乡|苏木|民族苏木|办事处))"
    )

    village_pat = re.compile(
        r"^([^省市区县旗镇乡村路街号]{1,40}?"
        r"(?:行政村|自然村|村委会|村民委员会|社区居民委员会|居民委员会|居委会|社区|嘎查|村))"
    )

    def normalize(x):
        if pd.isna(x):
            return ""
        return re.sub(r"\s+", "", str(x).strip())

    def consume(pattern, text):
        m = pattern.match(text)
        if not m:
            return None, text
        v = m.group(1)
        return v, text[len(v):]

    def infer_municipality(text):
        for key, full_name in municipalities.items():
            if key in text:
                return full_name
        return None

    def dedupe_by_province(text):
        m = re.search(
            r"(北京市|上海市|天津市|重庆市|"
            r"内蒙古自治区|广西壮族自治区|宁夏回族自治区|新疆维吾尔自治区|西藏自治区|"
            r"香港特别行政区|澳门特别行政区|[^省市区县]{2,10}省)",
            text
        )
        return text[m.start():] if m else text

    def parse_one(addr):
        raw = normalize(addr)
        text = dedupe_by_province(raw)

        province = city = county = town = village = street = None

        # 1. 先识别省份/直辖市
        province, text = consume(province_pat, text)

        # 2. 若省份为空，但原地址包含直辖市名称，则补省份
        if province is None:
            province = infer_municipality(raw)

        # 3. 直辖市规则：省份=直辖市，区=地级市，不放县级
        if province in {"北京市", "上海市", "天津市", "重庆市"}:
            if text.startswith(province):
                text = text[len(province):]

            city, text = consume(district_pat, text)
            county = None

        else:
            # 4. 普通省份：先识别地级市
            city, text = consume(city_pat, text)

            # 5. 计划单列市补省份
            if province is None and city in sub_provincial_city_to_province:
                province = sub_provincial_city_to_province[city]

            # 6. 县级
            county, text = consume(district_pat, text)

        town, text = consume(town_pat, text)
        village, text = consume(village_pat, text)

        street = text.strip("，, ") or None

        return pd.Series([province, city, county, town, village, street])

    cols = [
        f"{prefix}省份",
        f"{prefix}地级市",
        f"{prefix}县级",
        f"{prefix}镇级",
        f"{prefix}村级",
        f"{prefix}街道",
    ]

    result[cols] = result[col].apply(parse_one)
    return result


def clean_province_suffix(df, col="省份"):
    """
    删除省级后缀:
    广西壮族自治区 -> 广西
    内蒙古自治区 -> 内蒙古
    北京市 -> 北京
    辽宁省 -> 辽宁
    """

    result = df.copy()

    mapping = {
        "北京市": "北京",
        "上海市": "上海",
        "天津市": "天津",
        "重庆市": "重庆",
        "中国四川": "四川",
        "中国四川省": "四川",
        "内蒙古自治区": "内蒙古",
        "广西壮族自治区": "广西",
        "宁夏回族自治区": "宁夏",
        "新疆维吾尔自治区": "新疆",
        "西藏自治区": "西藏",

        "香港特别行政区": "香港",
        "澳门特别行政区": "澳门",
    }

    def clean(x):
        if pd.isna(x):
            return x

        x = str(x).strip()

        # 特殊省级名称
        if x in mapping:
            return mapping[x]

        # 普通 xx省
        if x.endswith("省"):
            return x[:-1]

        # 避免漏掉普通 xx市（理论上直辖市上面已处理）
        if x.endswith("市"):
            return x[:-1]

        return x

    result[col] = result[col].apply(clean)

    return result



def fill_province_from_org_name(df, province_col='地址_省份',
    org_name_col='机构详细信息__机构名称'):
    """
    仅填充 province_col 为空的行，
    根据 org_name_col 中包含的省份关键词补全省份
    """

    # 精准关键词映射（可自行补充/调整）
    province_map = {
        "北京": "北京",
        "天津": "天津",
        "上海": "上海",
        "重庆": "重庆",

        "河北": "河北",
        "山西": "山西",
        "辽宁": "辽宁",
        "吉林": "吉林",
        "黑龙江": "黑龙江",
        "江苏": "江苏",
        "浙江": "浙江",
        "安徽": "安徽",
        "福建": "福建",
        "江西": "江西",
        "山东": "山东",
        "河南": "河南",
        "湖北": "湖北",
        "湖南": "湖南",
        "广东": "广东",
        "海南": "海南",
        "四川": "四川",
        "贵州": "贵州",
        "云南": "云南",
        "陕西": "陕西",
        "甘肃": "甘肃",
        "青海": "青海",

        "内蒙古": "内蒙古",
        "广西": "广西",
        "西藏": "西藏",
        "宁夏": "宁夏",
        "新疆": "新疆",

        "香港": "香港",
        "澳门": "澳门",
        "台湾": "台湾",

        "大连": "辽宁",
    }

    # 长词优先（避免如 内蒙古 被 内蒙 截断，可扩展时有用）
    keywords = sorted(province_map.keys(), key=len, reverse=True)
    pattern = re.compile("|".join(map(re.escape, keywords)))

    def extract_province(x):
        if pd.isna(x):
            return None
        m = pattern.search(str(x))
        return province_map[m.group()] if m else None

    mask = (
        df[province_col].isna() |
        (df[province_col].astype(str).str.strip() == "")
    )

    df.loc[mask, province_col] = df.loc[mask, org_name_col].apply(extract_province)

    return df


PROVINCE_SUFFIXES = (
    "省", "市", "自治区", "壮族自治区", "回族自治区",
    "维吾尔自治区", "特别行政区"
)

def normalize_province_name(name):
    if not name:
        return None

    name = str(name).strip()

    replacements = {
        "内蒙古自治区": "内蒙古",
        "广西壮族自治区": "广西",
        "西藏自治区": "西藏",
        "宁夏回族自治区": "宁夏",
        "新疆维吾尔自治区": "新疆",
        "香港特别行政区": "香港",
        "澳门特别行政区": "澳门",
        "北京市": "北京",
        "天津市": "天津",
        "上海市": "上海",
        "重庆市": "重庆",
    }

    if name in replacements:
        return replacements[name]

    for suffix in PROVINCE_SUFFIXES:
        if name.endswith(suffix):
            return name[:-len(suffix)]

    return name


def get_province_by_city_or_county(place_name, user_agent="province_filler"):
    """
    传入城市/县级行政区名称，返回所属省份简称
    例如：南宁市 -> 广西；深圳市 -> 广东；义乌市 -> 浙江
    """
    if pd.isna(place_name) or str(place_name).strip() == "":
        return None

    geolocator = Nominatim(user_agent=user_agent)
    geocode = RateLimiter(
        geolocator.geocode,
        min_delay_seconds=1,
        max_retries=2,
        error_wait_seconds=2
    )

    query = f"{place_name}, 中国"

    location = geocode(
        query,
        language="zh-CN",
        addressdetails=True,
        country_codes="cn",
        exactly_one=True
    )

    if location is None:
        return None

    address = location.raw.get("address", {})

    province = (
        address.get("state") or
        address.get("province") or
        address.get("region")
    )

    return normalize_province_name(province)


def fill_missing_province_by_geopy(
    df,
    province_col,
    place_col,
    get_province_func=get_province_by_city_or_county
):
    """
    对 province_col 为空的行，根据 place_col 中的城市/县区名称补全省份
    """
    mask = (
        df[province_col].isna() |
        (df[province_col].astype(str).str.strip() == "")
    )

    cache = {}

    def resolve(place):
        if pd.isna(place) or str(place).strip() == "":
            return None

        place = str(place).strip()

        if place not in cache:
            cache[place] = get_province_func(place)

        return cache[place]

    df.loc[mask, province_col] = df.loc[mask, place_col].apply(resolve)

    return df


import pandas as pd

ZIP_TO_PROVINCE = {
    '10':'北京',
    '20':'上海',
    '30':'天津',
    '40':'重庆',

    '05':'河北',
    '06':'河北',
    '07':'河北',
    '03':'山西',
    '04':'山西',
    '14':'山西', # 存疑
    '11':'辽宁',
    '12':'辽宁',
    '13':'吉林',
    '15':'黑龙江',
    '16':'黑龙江',


    '21':'江苏',
    '22':'江苏',
    '31':'浙江',
    '23':'安徽',
    '24':'安徽',
    '35':'福建',
    '36':'福建',
    '33':'江西',
    '34':'江西', # 340022 340062是武汉的，但我们的数据中没有这个地方
    '25':'山东',
    '26':'山东',
    '27':'山东',
    '37':'山东', # 存疑 目前就他一个


    '45':'河南',
    '46':'河南',
    '47':'河南',
    '43':'湖北',
    '44':'湖北',
    '41':'湖南',
    '42':'湖南',
    '57':'海南',

    '61':'四川',
    '62':'四川',
    '63':'四川',
    '64':'四川',
    '55':'贵州',
    '65':'云南',
    '66':'云南',
    '67':'云南',

    '71':'陕西',
    '72':'陕西',
    '73':'甘肃',
    '74':'甘肃',
    '81':'青海',

    '75':'宁夏',
    '83':'新疆',
    '84':'新疆',
    '85':'西藏',
    '01':'内蒙古',
    '02':'内蒙古',
    '53':'广西',
    '54':'广西',

    '50':'广东',
    '51':'广东',
    '52':'广东',# 珠海部分号段可补
}
def get_province_by_zip(zip_code):
    """
    数字/字符串邮编 -> 省份
    自动补零到6位
    """

    if pd.isna(zip_code):
        return None

    try:
        # 保留整数（防止 100000.0）
        zip_code = str(int(float(zip_code))).zfill(6)
    except:
        # 万一原本就是字符串，提取数字后补零
        digits = ''.join(c for c in str(zip_code) if c.isdigit())
        if not digits:
            return None
        zip_code = digits.zfill(6)

    return ZIP_TO_PROVINCE.get(zip_code[:2])

def fill_missing_province_by_zip(
        df,
        province_col,
        zip_col,
        zip_func=get_province_by_zip):

    mask = (
        df[province_col].isna()
        | (df[province_col].astype(str).str.strip() == "")
    )

    df.loc[mask, province_col] = (
        df.loc[mask, zip_col]
        .apply(zip_func)
    )

    return df

def load_city_province_json(json_path):
    with open(json_path, "r", encoding="utf-8") as f:
        return json.load(f)

def fill_missing_province_by_city_map(df, city_map, province_col = "地址_省份", city_col = "地址_地级市",):
    mask = (
        df[province_col].isna() |
        (df[province_col].astype(str).str.strip() == "")
    )

    df.loc[mask, province_col] = df.loc[mask, city_col].map(city_map)

    return df
if __name__ == "__main__":
    # directory = Path("output_detail")
    directory = Path("All_branches")
    # records = parse_txt_directory_to_df(directory)
    # records = split_org_address(records)
    # records = clean_province_suffix(records, col="地址_省份")
    # records.to_csv(r"records_全部许可证（截止20260413）.csv")
    city_map = load_city_province_json("spec_city_index.json")

    records = pd.read_csv(r"records_全部许可证（截止20260413）.csv")
    records = fill_province_from_org_name(records)
    records = fill_province_from_org_name(records, org_name_col="机构详细信息__机构住所")
    records = fill_province_from_org_name(records, org_name_col="机构详细信息__机构名称")
    records = fill_province_from_org_name(records, org_name_col="变更前机构信息__机构地址")

    records = fill_missing_province_by_city_map(records, city_map) #org_name_col="机构详细信息__机构住所")
    # records = fill_province_from_org_name(records, org_name_col="机构详细信息__机构名称")
    # records = fill_province_from_org_name(records, org_name_col="变更前机构信息__机构地址")
    # records = fill_missing_province_by_city_map(records, city_map)
    records = fill_missing_province_by_zip(
        records,
        "地址_省份",
        "机构详细信息__邮政编码"
    )
    records_left = records[records["地址_省份"].isna()]
    # records_left = records_left [~records_left["机构详细信息__邮政编码"].isna()]

    records_left.to_excel(
        r"records_待处决.xlsx",
        index=False)

    records.to_csv(
        r"records_全部许可证（截止20260413）.csv",
        index=False)
    # records.to_csv(r"D:\研究生课程\26春\保险法律与监管\论文\强监管与险企行为\Data_Analysis\Raw_Data\dta文件\原始数据\records.csv", index=False)