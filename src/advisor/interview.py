"""面试问答生成。"""
import json
import re
from typing import Optional

from src.llm.client import LLMClient
from src.llm.prompts import interview_qa_prompt


class InterviewAdvisor:
    def __init__(self, llm: Optional[LLMClient] = None):
        self.llm = llm or LLMClient()

    def generate_qa(self, jd_text: str, count: int = 10) -> list[dict]:
        prompt = interview_qa_prompt(jd_text, count)
        raw = self.llm.chat(prompt, system="你是技术面试官，输出严格 JSON。")
        return self._parse_json_array(raw)

    @staticmethod
    def _parse_json_array(text: str) -> list[dict]:
        text = text.strip()
        match = re.search(r"\[[\s\S]*\]", text)
        if not match:
            return [{"question": "解析失败", "answer": text, "difficulty": "medium", "topic": ""}]
        try:
            data = json.loads(match.group())
            if isinstance(data, list):
                return data
        except json.JSONDecodeError:
            pass
        return [{"question": "解析失败", "answer": text, "difficulty": "medium", "topic": ""}]
