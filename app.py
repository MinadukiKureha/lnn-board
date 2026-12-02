import streamlit as st
import pandas as pd
import subprocess
import os
from datetime import datetime, timezone, timedelta


def get_last_updated():
    """优先取 Git 最后提交时间，失败则回退到 CSV 文件修改时间"""
    try:
        result = subprocess.run(
            ["git", "log", "-1", "--format=%cI"],
            capture_output=True,
            text=True,
            check=True,
        )
        iso_time = result.stdout.strip()
        if iso_time:
            dt = datetime.fromisoformat(iso_time)
            return dt.astimezone(timezone(timedelta(hours=8)))
    except Exception:
        pass

    try:
        mtime = os.path.getmtime("data/achievements.csv")
        dt = datetime.fromtimestamp(mtime, tz=timezone.utc)
        return dt.astimezone(timezone(timedelta(hours=8)))
    except Exception:
        return None


st.set_page_config(page_title="国人LNN机师榜", layout="wide")

# 读取数据
df = pd.read_csv("data/achievements.csv", encoding="utf-8-sig", dtype={"UID": str})

# 清洗 UID
df["UID"] = (
    df["UID"]
    .fillna("")
    .astype(str)
    .str.strip()
    .str.lstrip("'")
    .str.strip()
)

# 日期转换
df["达成日期"] = pd.to_datetime(df["达成日期"], errors="coerce")


def render_credit():
    st.markdown(
        '<small>声明：本榜单仅为个人记录，收录的成绩**不代表**圈内公认的成绩</small>',
        unsafe_allow_html=True,
    )


def render_leaderboard(category: str, last_updated):
    """渲染指定类型的成就榜，底部显示记录数、玩家数和最后更新时间"""
    render_credit()

    page_df = df[df["类型"] == category].copy()

    if page_df.empty:
        st.info(f"暂无{category}作品的LNN记录。")
        return

    col1, col2, col3 = st.columns(3)

    with col1:
        player_options = ["全部"] + sorted(page_df["玩家名"].dropna().unique().tolist())
        sel_player = st.selectbox("按玩家筛选", player_options, key=f"{category}_player")

    with col2:
        game_options = ["全部"] + sorted(page_df["作品"].dropna().unique().tolist())
        sel_game = st.selectbox("按作品筛选", game_options, key=f"{category}_game")

    mech_pool = page_df.copy()
    if sel_game != "全部":
        mech_pool = mech_pool[mech_pool["作品"] == sel_game]

    mech_options = ["全部"] + sorted(mech_pool["机体"].dropna().unique().tolist())

    last_game_key = f"{category}_last_game"
    mech_key = f"{category}_mech"
    if st.session_state.get(last_game_key) != sel_game:
        st.session_state[mech_key] = "全部"
        st.session_state[last_game_key] = sel_game

    with col3:
        sel_mech = st.selectbox("按机体筛选", mech_options, key=mech_key)

    filtered = page_df.copy()
    if sel_player != "全部":
        filtered = filtered[filtered["玩家名"] == sel_player]
    if sel_game != "全部":
        filtered = filtered[filtered["作品"] == sel_game]
    if sel_mech != "全部":
        filtered = filtered[filtered["机体"] == sel_mech]

    display_df = filtered.copy()
    display_df["UID"] = display_df["UID"].apply(
        lambda x: f"https://space.bilibili.com/{x}" if x.strip() != "" else None
    )

    display_columns = ["玩家名", "UID", "作品", "机体", "达成日期", "录像链接", "备注"]
    display_df = display_df[display_columns]

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "UID": st.column_config.LinkColumn(
                "UID",
                display_text=r"space\.bilibili\.com/([^/]+)",
            ),
            "录像链接": st.column_config.LinkColumn("录像链接"),
            "达成日期": st.column_config.DateColumn("达成日期", format="YYYY-MM-DD"),
        },
    )

    player_count = filtered["玩家名"].dropna().nunique()
    updated_text = (
        last_updated.strftime("%Y-%m-%d %H:%M") if last_updated else "未知"
    )
    st.caption(
        f"共 {len(filtered)} 条记录，共 {player_count} 位玩家　|　"
        f"最后更新：{updated_text}（北京时间）"
    )


# 获取最后更新时间
last_updated = get_last_updated()

# 顶部标签页切换
tab1, tab2 = st.tabs(["官作", "同人作"])

with tab1:
    st.title("国人LNN机师榜")
    render_leaderboard("官方", last_updated)

with tab2:
    st.title("国人LNN机师榜")
    render_leaderboard("同人", last_updated)