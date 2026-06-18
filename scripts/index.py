"""CLI 向量化与检索入口。"""
import argparse

from src.bootstrap import setup_path

setup_path()

from src.rag.indexer import JDIndexer  # noqa: E402
from src.rag.retriever import JDRetriever  # noqa: E402
from src.utils.helpers import logger  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description="JD 向量化索引与检索")
    parser.add_argument("--query", "-q", help="语义检索查询")
    parser.add_argument("--top-k", type=int, default=5, help="返回结果数")
    args = parser.parse_args()

    if args.query:
        results = JDRetriever().search_jds(args.query, top_k=args.top_k)
        if not results:
            print("未找到相关结果，请先运行: python scripts/index.py")
            return
        for i, r in enumerate(results, 1):
            meta = r.get("metadata", {})
            print(f"\n--- 结果 {i} (score={r.get('score')}) ---")
            print(f"职位: {meta.get('title', '')} @ {meta.get('company', '')}")
            print(f"薪资: {meta.get('salary', '')} | 地点: {meta.get('location', '')}")
            print(f"片段: {r.get('document', '')[:300]}...")
    else:
        stats = JDIndexer().index_all_unindexed()
        logger.info("索引完成: %s", stats)
        print(
            f"索引完成: {stats['jobs']} 条职位, {stats['chunks']} 个文本块, "
            f"剩余待索引 {stats['pending']}"
        )


if __name__ == "__main__":
    main()
