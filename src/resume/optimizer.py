"""简历优化器。"""
from typing import Optional

from src.llm.client import LLMClient
from src.llm.prompts import resume_optimize_prompt
from src.rag.retriever import JDRetriever
from src.resume.experience import ExperienceStore


class ResumeOptimizer:
    def __init__(
        self,
        llm: Optional[LLMClient] = None,
        experience_store: Optional[ExperienceStore] = None,
        retriever: Optional[JDRetriever] = None,
    ):
        self.llm = llm or LLMClient()
        self.experience_store = experience_store or ExperienceStore()
        self.retriever = retriever or JDRetriever()

    def optimize(
        self,
        jd_text: str,
        resume_text: str = "",
        use_rag: bool = True,
    ) -> str:
        experiences = self.experience_store.load()

        enhanced_jd = jd_text
        if use_rag:
            similar = self.retriever.search_jds(jd_text[:200], top_k=3)
            if similar:
                snippets = "\n".join(s["document"] for s in similar)
                enhanced_jd = f"{jd_text}\n\n【相似岗位参考】\n{snippets}"

        prompt = resume_optimize_prompt(enhanced_jd, experiences, resume_text)
        return self.llm.chat(prompt, system="你是专业简历优化顾问，绝不编造经历。")
