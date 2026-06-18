"""各模块 Prompt 模板。"""
import json


def resume_optimize_prompt(jd_text: str, experiences: dict, resume_text: str = "") -> str:
    return f"""你是一个专业的简历优化专家。请根据职位描述（JD）优化简历。

核心约束：只能从【个人经历库】中选择真实经历，绝对不能编造任何信息。

【职位描述】
{jd_text}

【个人经历库】
{json.dumps(experiences, ensure_ascii=False, indent=2)}

【当前简历（如有）】
{resume_text or "无"}

请按以下结构输出 Markdown：

## 匹配度分析
- 列出 JD 核心关键词及是否在经历库中覆盖

## 优化后简历
按重要性重排并润色经历，保留事实不变

## 改进建议
列出 3-5 条可操作的简历改进点
"""


def learning_plan_prompt(current_skills: list[str], jd_text: str) -> str:
    skills = ", ".join(current_skills) if current_skills else "未提供"
    return f"""你是职业规划师。根据目标岗位要求，为用户制定 3 个月学习计划。

【当前技能】
{skills}

【目标岗位要求】
{jd_text}

请输出 Markdown，包含：
1. 技能缺口分析（已有 / 缺失 / 加分项）
2. 3 个月学习计划（按周，标注优先级 P0/P1/P2）
3. 推荐学习资源（课程、书籍、论文、开源项目）
4. 每周检验标准
"""


def interview_qa_prompt(jd_text: str, count: int = 10) -> str:
    return f"""你是技术面试官。根据以下 JD 生成 {count} 道面试模拟题。

【职位描述】
{jd_text}

请严格输出 JSON 数组，每项包含：
- question: 问题
- answer: 参考答案
- difficulty: easy/medium/hard
- topic: 考察点

不要输出 JSON 以外的内容。
"""
