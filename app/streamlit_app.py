"""
荷兰 IND 认可担保人（KM签证雇主）查询网站 —— MVP

免费区：搜索/浏览最新一期IND官方名单。
会员区（占位）：查看月度"新增/移除"公司变化 + 导出Excel。
  当前用一个演示兑换码做门槛，还没有接入真正的Stripe订阅——
  后续把 `unlocked` 的判断逻辑换成查Stripe订阅状态即可。
"""

import io
import pathlib

import pandas as pd
import streamlit as st

DATA_DIR = pathlib.Path(__file__).resolve().parent.parent / "data"
SNAPSHOT_DIR = DATA_DIR / "snapshots"
DIFF_DIR = DATA_DIR / "diffs"

DEMO_UNLOCK_CODE = "DEMO2026"  # TODO: 上线前换成真正的Stripe订阅状态校验

st.set_page_config(page_title="荷兰KM认可雇主查询", page_icon="🇳🇱", layout="wide")


@st.cache_data
def load_latest_snapshot():
    files = sorted(SNAPSHOT_DIR.glob("*.csv"))
    if not files:
        return None, None
    latest = files[-1]
    df = pd.read_csv(latest, dtype={"kvk_nummer": str}, keep_default_na=False)
    return df, latest.stem


@st.cache_data
def load_diff_for(month_key):
    path = DIFF_DIR / f"{month_key}.csv"
    if not path.exists():
        return None
    return pd.read_csv(path, dtype={"kvk_nummer": str}, keep_default_na=False)


def to_excel_bytes(df):
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False)
    return buffer.getvalue()


df, month_key = load_latest_snapshot()

st.title("🇳🇱 荷兰 IND 认可担保人（KM签证雇主）查询")
st.caption(
    "数据来源：IND官方公开名单（openbaar register erkende referenten）。"
    "本网站与IND无隶属关系，仅做整理展示，内容以IND官网最新公布为准，请以官网为最终依据。"
)

if df is None:
    st.warning("还没有抓到任何数据。先在本地运行一次：`python scraper/fetch_ind_list.py`")
    st.stop()

st.caption(f"当前数据版本：{month_key}（共收录 {len(df)} 家机构，每月自动更新一次）")

query = st.text_input("🔍 搜索公司名 或 KVK号", "")
if query:
    mask = df["organisatie"].str.contains(query, case=False, na=False) | df[
        "kvk_nummer"
    ].str.contains(query, na=False)
    result = df[mask]
    st.caption(f"找到 {len(result)} 条结果")
else:
    result = df.head(50)
    st.caption("默认只显示前50条，输入公司名或KVK号关键词缩小范围。")

st.dataframe(result, use_container_width=True, hide_index=True)

st.divider()
st.header("🔒 会员专区")
st.write("会员可以查看每月相比上一期「新增」和「被移除」的公司名单，并导出完整数据表（Excel）。")

code = st.text_input("输入兑换码/会员邮箱解锁", "", type="password")
unlocked = code.strip() == DEMO_UNLOCK_CODE

if not unlocked:
    st.info(f"MVP测试阶段可输入演示码 `{DEMO_UNLOCK_CODE}` 体验会员功能（正式上线后会换成真实付费校验）。")
else:
    diff_df = load_diff_for(month_key)
    if diff_df is None or diff_df.empty:
        st.success("本月暂无变化数据（可能是第一期，还没有上月数据可对比）。")
    else:
        added = diff_df[diff_df["change"] == "新增"]
        removed = diff_df[diff_df["change"] == "移除"]
        col1, col2 = st.columns(2)
        with col1:
            st.subheader(f"🆕 新增 {len(added)} 家")
            st.dataframe(
                added[["organisatie", "kvk_nummer"]], hide_index=True, use_container_width=True
            )
        with col2:
            st.subheader(f"❌ 被移除 {len(removed)} 家")
            st.dataframe(
                removed[["organisatie", "kvk_nummer"]], hide_index=True, use_container_width=True
            )

    st.download_button(
        "⬇️ 下载完整名单（Excel）",
        data=to_excel_bytes(df),
        file_name=f"ind_erkende_referenten_{month_key}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
