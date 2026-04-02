#!/usr/bin/env python3
"""
快速预览工具 - 检查 RAG chunks 质量
"""
import json
import random
from pathlib import Path


def main():
    jsonl_file = Path("output/chunks/rag_chunks.jsonl")
    
    if not jsonl_file.exists():
        print("❌ 未找到 output/chunks/rag_chunks.jsonl")
        print("💡 请先运行: python scripts/run_pipeline.py")
        return
    
    # 读取所有 chunks
    chunks = []
    with open(jsonl_file, 'r', encoding='utf-8') as f:
        for line in f:
            chunks.append(json.loads(line))
    
    print("=" * 80)
    print("🔍 RAG Chunks 快速预览")
    print("=" * 80)
    print(f"\n📊 总数: {len(chunks)} 条")
    
    # 质量分布
    excellent = sum(1 for c in chunks if c['quality_score'] >= 0.9)
    good = sum(1 for c in chunks if 0.7 <= c['quality_score'] < 0.9)
    fair = sum(1 for c in chunks if 0.5 <= c['quality_score'] < 0.7)
    poor = sum(1 for c in chunks if c['quality_score'] < 0.5)
    
    print(f"\n⭐ 质量分布:")
    print(f"   优秀 (≥0.9): {excellent} ({excellent/len(chunks)*100:.1f}%)")
    print(f"   良好 (0.7-0.9): {good} ({good/len(chunks)*100:.1f}%)")
    print(f"   及格 (0.5-0.7): {fair} ({fair/len(chunks)*100:.1f}%)")
    print(f"   不合格 (<0.5): {poor} ({poor/len(chunks)*100:.1f}%)")
    
    # 长度分布
    lengths = [c['char_count'] for c in chunks]
    avg_len = sum(lengths) / len(lengths)
    min_len = min(lengths)
    max_len = max(lengths)
    
    print(f"\n📏 长度分布:")
    print(f"   平均: {avg_len:.0f} 字")
    print(f"   最短: {min_len} 字")
    print(f"   最长: {max_len} 字")
    
    # 随机抽样 5 条
    print("\n" + "=" * 80)
    print("🎲 随机抽样 5 条 (供质量检查)")
    print("=" * 80)
    
    samples = random.sample(chunks, min(5, len(chunks)))
    for i, chunk in enumerate(samples, 1):
        print(f"\n【样本 {i}】")
        print(f"ID: {chunk['chunk_id']}")
        print(f"位置: 页 {chunk['page_start']}-{chunk['page_end']}")
        print(f"层级: {chunk.get('part_title', 'N/A')[:30]}... > {chunk.get('section_title', 'N/A')[:30]}...")
        print(f"长度: {chunk['char_count']} 字")
        print(f"标签: {', '.join(chunk['tags'])}")
        print(f"质量: {chunk['quality_score']:.2f}")
        print(f"内容预览:")
        content = chunk['content'][:200].replace('\n', ' ')
        print(f"   {content}...")
    
    # 热门标签
    print("\n" + "=" * 80)
    print("🏷️  热门标签 TOP 5")
    print("=" * 80)
    
    tag_counts = {}
    for chunk in chunks:
        for tag in chunk['tags']:
            tag_counts[tag] = tag_counts.get(tag, 0) + 1
    
    top_tags = sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)[:5]
    for tag, count in top_tags:
        print(f"   {tag}: {count} 次 ({count/len(chunks)*100:.1f}%)")
    
    print("\n" + "=" * 80)
    print("✅ 预览完成！详细报告请查看: output/chunks/report.txt")
    print("=" * 80)


if __name__ == "__main__":
    main()
