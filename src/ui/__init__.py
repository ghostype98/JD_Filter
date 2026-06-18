"""Streamlit 共享 UI 组件。"""
import streamlit as st

from src.storage.db import JobDatabase
from src.storage.models import Job


@st.cache_resource
def get_db() -> JobDatabase:
    return JobDatabase()


def job_selector(jobs: list[Job], label: str = "选择目标岗位", key: str | None = None) -> str:
    """从 JD 库选择职位，返回 jd_text。"""
    if not jobs:
        st.info("JD 库为空，请先采集或手动粘贴")
        return ""

    options = {f"{j.title} @ {j.company}": j for j in jobs}
    selected = st.selectbox(label, list(options.keys()), key=key)
    job = options.get(selected)
    if not job:
        return ""
    return job.jd_text or job.title


def render_job_card(job: Job, max_chars: int = 800) -> None:
    with st.expander(f"{job.title} | {job.company} | {job.salary}"):
        col1, col2 = st.columns(2)
        col1.write(f"**地点**: {job.location}")
        col2.write(f"**关键词**: {job.search_keyword}")
        st.caption(f"采集时间: {job.crawl_time}")
        preview = job.jd_text[:max_chars]
        st.write(preview + ("..." if len(job.jd_text) > max_chars else ""))
