"""Streamlit 主入口 - 求职智能助理。"""
import asyncio
import json
import tempfile
from pathlib import Path

import streamlit as st

from src.bootstrap import setup_path

setup_path()

from config.settings import (  # noqa: E402
    DEEPSEEK_API_KEY,
    DEFAULT_CITY,
    EMBEDDING_MODEL,
    JD_EXPIRE_DAYS,
    SEARCH_KEYWORDS,
)
from src.advisor.interview import InterviewAdvisor  # noqa: E402
from src.advisor.learning import LearningAdvisor  # noqa: E402
from src.rag.indexer import JDIndexer  # noqa: E402
from src.rag.retriever import JDRetriever  # noqa: E402
from src.resume.experience import ExperienceStore  # noqa: E402
from src.resume.optimizer import ResumeOptimizer  # noqa: E402
from src.resume.parser import parse_resume  # noqa: E402
from src.scraper.zhaopin import ZhaopinScraper  # noqa: E402
from src.ui import get_db, job_selector, render_job_card  # noqa: E402

st.set_page_config(page_title="求职智能助理", page_icon="📋", layout="wide")

PAGES = ["数据采集", "JD 检索", "简历优化", "学习路线", "面试准备", "设置"]


@st.cache_resource
def get_retriever() -> JDRetriever:
    return JDRetriever()


def sidebar():
    st.sidebar.title("求职智能助理")
    page = st.sidebar.radio("导航", PAGES)

    db = get_db()
    stats = db.get_stats()
    st.sidebar.metric("JD 总数", stats["total"])
    st.sidebar.metric("待索引", stats["unindexed"])

    if stats["top_keywords"]:
        st.sidebar.caption("热门关键词")
        for kw, cnt in stats["top_keywords"]:
            st.sidebar.text(f"  {kw}: {cnt}")

    if not DEEPSEEK_API_KEY:
        st.sidebar.warning("未配置 DEEPSEEK_API_KEY")
    return page


def page_crawl():
    st.header("数据采集")
    col1, col2, col3 = st.columns(3)
    with col1:
        keyword = st.text_input(
            "搜索关键词", value=SEARCH_KEYWORDS[0] if SEARCH_KEYWORDS else "Python开发"
        )
    with col2:
        city = st.text_input("城市", value=DEFAULT_CITY)
    with col3:
        pages = st.number_input("采集页数", min_value=1, max_value=20, value=3)

    headed = st.checkbox("显示浏览器（调试）", value=False)
    col_a, col_b = st.columns(2)

    with col_a:
        if st.button("开始采集", type="primary", use_container_width=True):
            with st.spinner("正在采集，请耐心等待..."):
                async def run():
                    scraper = ZhaopinScraper()
                    db = get_db()
                    try:
                        jobs = await scraper.search(
                            keyword=keyword, city=city, max_pages=pages, headless=not headed
                        )
                        return db.bulk_insert(jobs), len(jobs)
                    finally:
                        await scraper.close()

                (inserted, skipped), total = asyncio.run(run())
                st.success(f"采集完成：共 {total} 条，新增 {inserted}，跳过重复 {skipped}")
                st.cache_resource.clear()

    with col_b:
        if st.button("索引新 JD", use_container_width=True):
            with st.spinner("正在向量化索引..."):
                stats = JDIndexer(get_db()).index_all_unindexed()
                st.success(
                    f"索引完成：{stats['jobs']} 条职位，{stats['chunks']} 个文本块"
                )
                st.cache_resource.clear()

    st.subheader("最新 JD 列表")
    jobs = get_db().list_jobs(limit=20)
    if not jobs:
        st.info("暂无数据，请先采集")
        return
    for job in jobs:
        render_job_card(job)


def page_search():
    st.header("JD 语义检索")
    query = st.text_input("搜索", placeholder="例如：需要 OpenCV 经验的济南 AI 岗")
    top_k = st.slider("返回数量", 1, 20, 5)

    if st.button("检索", type="primary") and query:
        with st.spinner("检索中..."):
            results = get_retriever().search_jds(query, top_k=top_k)
        if not results:
            st.warning("未找到结果，请先采集并索引 JD")
            return
        for i, r in enumerate(results, 1):
            meta = r.get("metadata", {})
            score = r.get("score", 0)
            st.markdown(f"### 结果 {i}: {meta.get('title', '')} `匹配度 {score}`")
            st.caption(
                f"{meta.get('company', '')} | {meta.get('salary', '')} | "
                f"{meta.get('location', '')}"
            )
            st.write(r.get("document", ""))
            st.divider()


def page_resume():
    st.header("简历优化")
    if not DEEPSEEK_API_KEY:
        st.error("请先在 .env 中配置 DEEPSEEK_API_KEY")
        return

    jobs = get_db().list_jobs(limit=50)
    jd_source = st.radio("JD 来源", ["从库中选择", "手动粘贴"])
    jd_text = job_selector(jobs) if jd_source == "从库中选择" else ""
    if jd_source == "手动粘贴":
        jd_text = st.text_area("粘贴职位描述", height=200)

    uploaded = st.file_uploader("上传简历（PDF/DOCX）", type=["pdf", "docx", "doc"])
    resume_text = ""
    if uploaded:
        suffix = Path(uploaded.name).suffix
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(uploaded.getvalue())
            tmp_path = tmp.name
        try:
            resume_text = parse_resume(tmp_path)
        finally:
            Path(tmp_path).unlink(missing_ok=True)

    if resume_text:
        with st.expander("解析后的简历"):
            st.markdown(resume_text[:3000])

    if st.button("生成优化简历", type="primary") and jd_text:
        with st.spinner("AI 优化中..."):
            result = ResumeOptimizer(retriever=get_retriever()).optimize(jd_text, resume_text)
        st.markdown(result)


def page_learning():
    st.header("学习路线")
    if not DEEPSEEK_API_KEY:
        st.error("请先在 .env 中配置 DEEPSEEK_API_KEY")
        return

    skills_text = st.text_input("当前技能（逗号分隔）", value="Python, PyTorch, OpenCV")
    current_skills = [s.strip() for s in skills_text.split(",") if s.strip()]

    jobs = get_db().list_jobs(limit=50)
    jd_text = st.text_area("目标岗位要求", height=200)
    if jobs:
        pick = st.selectbox("或从 JD 库选择", ["手动输入"] + [f"{j.title} @ {j.company}" for j in jobs])
        if pick != "手动输入":
            for j in jobs:
                if f"{j.title} @ {j.company}" == pick:
                    jd_text = j.jd_text
                    break

    if st.button("生成学习计划", type="primary") and jd_text:
        with st.spinner("生成中..."):
            plan = LearningAdvisor(retriever=get_retriever()).generate_plan(current_skills, jd_text)
        st.markdown(plan)


def page_interview():
    st.header("面试准备")
    if not DEEPSEEK_API_KEY:
        st.error("请先在 .env 中配置 DEEPSEEK_API_KEY")
        return

    jobs = get_db().list_jobs(limit=50)
    jd_text = st.text_area("职位描述", height=200)
    count = st.slider("题目数量", 5, 20, 10)

    if jobs:
        pick = st.selectbox(
            "从 JD 库选择", ["手动输入"] + [f"{j.title} @ {j.company}" for j in jobs], key="iv"
        )
        if pick != "手动输入":
            for j in jobs:
                if f"{j.title} @ {j.company}" == pick:
                    jd_text = j.jd_text
                    break

    if st.button("生成面试题", type="primary") and jd_text:
        with st.spinner("生成中..."):
            qa_list = InterviewAdvisor().generate_qa(jd_text, count=count)
        for i, qa in enumerate(qa_list, 1):
            with st.expander(f"Q{i}: {qa.get('question', '')} [{qa.get('difficulty', '')}]"):
                st.write(f"**考察点**: {qa.get('topic', '')}")
                st.write(qa.get("answer", ""))


def page_settings():
    st.header("设置")
    c1, c2, c3 = st.columns(3)
    c1.write(f"**默认城市**: {DEFAULT_CITY}")
    c2.write(f"**JD 有效期**: {JD_EXPIRE_DAYS} 天")
    c3.write(f"**API Key**: {'已配置' if DEEPSEEK_API_KEY else '未配置'}")
    st.write(f"**嵌入模型**: `{EMBEDDING_MODEL}`")

    st.subheader("个人经历库")
    store = ExperienceStore()
    data = store.load()
    edited = st.text_area(
        "经历库 JSON", value=json.dumps(data, ensure_ascii=False, indent=2), height=400
    )
    if st.button("保存经历库"):
        try:
            store.save(json.loads(edited))
            st.success("已保存")
        except json.JSONDecodeError as e:
            st.error(f"JSON 格式错误: {e}")


def main():
    page = sidebar()
    pages = {
        "数据采集": page_crawl,
        "JD 检索": page_search,
        "简历优化": page_resume,
        "学习路线": page_learning,
        "面试准备": page_interview,
        "设置": page_settings,
    }
    pages[page]()


if __name__ == "__main__":
    main()
