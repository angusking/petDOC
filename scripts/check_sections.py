import json
import random

sections = json.load(open('output/intermediate/structured_sections.json', encoding='utf-8'))

print(f"总节数: {len(sections)}")
print("\n前10个section:")
for i, s in enumerate(sections[:10]):
    print(f"{i+1}. {s['section_title'][:50]}")
    print(f"   页{s['page_start']}-{s['page_end']}, {s['char_count']}字")

print("\n长度统计:")
char_counts = [s['char_count'] for s in sections]
print(f"平均长度: {sum(char_counts)/len(char_counts):.0f} 字")
print(f"最短: {min(char_counts)} 字")
print(f"最长: {max(char_counts)} 字")

print("\n长度分布:")
print(f"<400字: {sum(1 for c in char_counts if c < 400)}")
print(f"400-800字: {sum(1 for c in char_counts if 400 <= c <= 800)}")
print(f"800-1200字: {sum(1 for c in char_counts if 800 < c <= 1200)}")
print(f">1200字: {sum(1 for c in char_counts if c > 1200)}")
