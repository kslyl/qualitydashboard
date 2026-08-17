import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime
import json, os

DATA_FILE = os.path.join(os.path.dirname(__file__), "data.json")

st.set_page_config(page_title="质量检验分析系统", page_icon="📊", layout="wide")

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"records": [], "dictionary": {}}

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

data = load_data()
records = data["records"]
dictionary = data.get("dictionary", {})
df = pd.DataFrame(records) if records else pd.DataFrame(columns=["date","source","problem","location","tag","created_at"])

st.markdown("""
<style>
    .stMetric {background: #f0f2f6; padding: 15px; border-radius: 10px;}
    .block-container {padding-top: 1rem;}
</style>
""", unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.markdown("# 📊 质量检验分析系统")
    st.markdown("---")
    page = st.radio("导航", ["📊 数据看板", "📋 数据录入", "🔍 明细查询", "📖 字典库管理"])

# ── 看板 ──
if page == "📊 数据看板":
    st.header("📊 数据看板")
    if df.empty:
        st.info("暂无数据，请先录入。")
        st.stop()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("总问题数", len(df))
    c2.metric("工位种类", df["location"].nunique())
    c3.metric("统计天数", df["date"].nunique())
    most = df["location"].value_counts().index[0] if not df.empty else "-"
    c4.metric("最多问题工位", most)

    st.markdown("---")
    col1, col2 = st.columns([2, 1])
    with col1:
        loc_counts = df["location"].value_counts().reset_index()
        loc_counts.columns = ["工位", "频率"]
        fig = px.bar(loc_counts, x="工位", y="频率", color="频率", color_continuous_scale="Blues", text="频率")
        fig.update_traces(textposition="outside"); fig.update_layout(height=400, xaxis_tickangle=-45)
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        fig2 = px.pie(loc_counts, names="工位", values="频率", color_discrete_sequence=px.colors.qualitative.Set3)
        fig2.update_traces(textposition="inside", textinfo="percent+label"); fig2.update_layout(height=400, showlegend=False)
        st.plotly_chart(fig2, use_container_width=True)

    st.markdown("---")
    n = st.slider("Top N", 5, 30, 15)
    pc = df.groupby(["location","problem"]).size().reset_index(name="频率").sort_values("频率", ascending=False).head(n)
    pc["标签"] = pc["location"] + " - " + pc["problem"]
    fig3 = px.bar(pc, x="频率", y="标签", orientation="h", color="频率", color_continuous_scale="Oranges", text="频率")
    fig3.update_layout(height=max(400, n*30), yaxis=dict(autorange="reversed")); fig3.update_traces(textposition="outside")
    st.plotly_chart(fig3, use_container_width=True)

    st.markdown("---")
    daily = df.groupby("date").size().reset_index(name="问题数").sort_values("date")
    fig4 = px.line(daily, x="date", y="问题数", markers=True); fig4.update_layout(height=300)
    st.plotly_chart(fig4, use_container_width=True)

# ── 录入 ──
elif page == "📋 数据录入":
    st.header("📋 数据录入")
    tab1, tab2 = st.tabs(["逐条录入", "批量录入"])
    with tab1:
        with st.form("entry", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                date = st.date_input("日期")
                source = st.selectbox("来源", ["三门交检", "过程质量控制群"])
            with c2:
                location = st.text_input("问题部位", placeholder="如：顶棚")
                problem = st.text_input("问题描述", placeholder="如：玻璃划伤")
            if st.form_submit_button("✅ 提交", type="primary", use_container_width=True):
                if problem.strip() and location.strip():
                    data["records"].append({"date": date.strftime("%Y-%m-%d"), "source": source,
                        "problem": problem.strip(), "location": location.strip(),
                        "tag": dictionary.get(problem.strip(), ""), "created_at": datetime.now().isoformat()})
                    save_data(data); st.success(f"✅ 已录入：{location} - {problem}"); st.rerun()
    with tab2:
        batch = st.text_area("批量输入（每行：日期,来源,问题描述,问题部位）", height=200)
        if st.button("📥 导入"):
            count = 0
            for line in batch.strip().split("\n"):
                parts = [p.strip() for p in line.split(",")]
                if len(parts) >= 4:
                    data["records"].append({"date": parts[0], "source": parts[1], "problem": parts[2],
                        "location": parts[3], "tag": dictionary.get(parts[2], ""), "created_at": datetime.now().isoformat()})
                    count += 1
            save_data(data); st.success(f"✅ 导入 {count} 条"); st.rerun()

    if not df.empty:
        st.markdown("---"); st.subheader("最近记录")
        for i, row in df.tail(10).iloc[::-1].iterrows():
            c1, c2, c3, c4 = st.columns([2, 2, 5, 1])
            c1.write(row["date"]); c2.write(row["source"]); c3.write(f"**{row['location']}** - {row['problem']}")
            if c4.button("❌", key=f"d{i}"): data["records"].pop(i); save_data(data); st.rerun()

# ── 明细 ──
elif page == "🔍 明细查询":
    st.header("🔍 明细查询")
    if df.empty: st.info("暂无数据"); st.stop()
    c1, c2, c3 = st.columns(3)
    with c1: s1 = st.selectbox("来源", ["全部"] + df["source"].unique().tolist())
    with c2: s2 = st.selectbox("工位", ["全部"] + sorted(df["location"].unique().tolist()))
    with c3: s3 = st.selectbox("日期", ["全部"] + sorted(df["date"].unique().tolist()))
    f = df.copy()
    if s1 != "全部": f = f[f["source"]==s1]
    if s2 != "全部": f = f[f["location"]==s2]
    if s3 != "全部": f = f[f["date"]==s3]
    st.write(f"共 {len(f)} 条")
    g = f.groupby(["location","problem"]).size().reset_index(name="频率").sort_values("频率", ascending=False)
    st.dataframe(g, use_container_width=True)
    st.markdown("---")
    d = f[["date","source","location","problem","tag"]].copy(); d.columns=["日期","来源","工位","问题","标签"]
    st.dataframe(d, use_container_width=True)

# ── 字典库 ──
elif page == "📖 字典库管理":
    st.header("📖 字典库管理")
    with st.form("dict", clear_on_submit=True):
        c1, c2 = st.columns(2)
        with c1: np = st.text_input("问题描述")
        with c2: nt = st.text_input("分类标签")
        if st.form_submit_button("➕ 添加"):
            if np.strip() and nt.strip():
                dictionary[np.strip()] = nt.strip()
                for r in data["records"]:
                    if r.get("problem") == np.strip(): r["tag"] = nt.strip()
                data["dictionary"] = dictionary; save_data(data); st.rerun()
    if dictionary:
        dd = pd.DataFrame([{"问题描述": k, "分类标签": v} for k, v in sorted(dictionary.items())])
        st.dataframe(dd, use_container_width=True)
        dl = st.selectbox("删除映射", [""] + list(dictionary.keys()))
        if dl and st.button("🗑️ 删除"): del dictionary[dl]; data["dictionary"] = dictionary; save_data(data); st.rerun()
    st.markdown("---"); st.subheader("未分类问题")
    if not df.empty:
        ut = df[df["tag"].fillna("")==""].problem.value_counts()
        if not ut.empty:
            for p, c in ut.items(): st.write(f"• **{p}** ({c}次)")
        else: st.success("✅ 全部已分类")
