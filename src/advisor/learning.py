"""学习路线顾问。"""
from typing import Optional

from src.llm.client import LLMClient
from src.llm.prompts import learning_plan_prompt
from src.rag.retriever import JDRetriever


class LearningAdvisor:
    def __init__(
        self,
        llm: Optional[LLMClient] = None,
        retriever: Optional[JDRetriever] = None,
    ):
        self.llm = llm or LLMClient()
        self.retriever = retriever or JDRetriever()

    def generate_plan(
        self,
        current_skills: list[str],
        jd_text: str,
        use_rag: bool = True,
    ) -> str:
        enhanced_jd = jd_text
        if use_rag:
            query = " ".join(current_skills[:5]) if current_skills else jd_text[:100]
            similar = self.retriever.search_jds(query, top_k=5)
            if similar:
                snippets = "\n---\n".join(
                    f"{s['metadata'].get('title', '')}: {s['document'][:200]}"
                    for s in similar
                )
                enhanced_jd = f"{jd_text}\n\n【市场同类岗位要求】\n{snippets}"

        prompt = learning_plan_prompt(current_skills, enhanced_jd)
        return self.llm.chat(prompt, system="你是资深职业规划师。")
