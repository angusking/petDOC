#!/usr/bin/env python3
"""
Task 7-8: 元数据生成模块
生成标签和质量评分
"""

import json
import re
from typing import List, Dict
from pathlib import Path


class MetadataGenerator:
    """元数据生成器"""
    
    def __init__(self, config_file: str = 'config/config.yaml'):
        self.config = self._load_config(config_file)
        self.predefined_tags = self.config['tagging']['predefined_tags']
        self.max_tags = self.config['tagging']['max_tags_per_chunk']
        self.quality_config = self.config['quality_scoring']
    
    def _load_config(self, config_file: str) -> dict:
        """加载配置"""
        import yaml
        with open(config_file, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    
    def enrich(self, chunks_data: List[dict]) -> List[dict]:
        """
        为 chunks 添加元数据
        
        Args:
            chunks_data: chunk 数据列表
            
        Returns:
            List[dict]: 带元数据的 chunk 列表
        """
        print(f"🏷️  开始生成元数据...")
        
        enriched_chunks = []
        
        for chunk in chunks_data:
            # 生成标签
            tags = self._extract_tags(chunk)
            
            # 计算质量分
            quality_score = self._calculate_quality(chunk)
            
            # 添加元数据
            chunk['tags'] = tags
            chunk['quality_score'] = quality_score
            
            enriched_chunks.append(chunk)
        
        # 统计
        high_quality = sum(1 for c in enriched_chunks 
                          if c['quality_score'] >= 0.7)
        
        print(f"✅ 元数据生成完成")
        print(f"   高质量 chunk (≥0.7): {high_quality}/{len(enriched_chunks)} ({high_quality/len(enriched_chunks)*100:.1f}%)")
        
        return enriched_chunks
    
    def _extract_tags(self, chunk: dict) -> List[str]:
        """提取标签"""
        tags = set()
        
        # 来源1：标题关键词
        title_text = f"{chunk['part_title']} {chunk['chapter_title']} {chunk['section_title']}"
        
        for tag in self.predefined_tags:
            if tag in title_text:
                tags.add(tag)
        
        # 来源2：正文高频词
        content = chunk['content']
        for tag in ['犬', '猫', '鸟', '鱼']:
            if content.count(tag) >= 3:
                tags.add(tag)
        
        # 来源3：特定领域词
        if any(word in content for word in ['病毒', '细菌', '感染']):
            tags.add('疾病')
        
        if any(word in content for word in ['手术', '治疗', '药物']):
            tags.add('治疗')
        
        if any(word in content for word in ['饲料', '营养', '喂养']):
            tags.add('喂养')
        
        # 限制数量
        return list(tags)[:self.max_tags]
    
    def _calculate_quality(self, chunk: dict) -> float:
        """计算质量分"""
        score = 0.6  # 基础分
        
        content = chunk['content']
        char_count = chunk['char_count']
        
        # 加分项
        if chunk['section_title']:
            score += self.quality_config['has_section_title']
        
        if 400 <= char_count <= 800:
            score += self.quality_config['length_in_range']
        
        # 中文占比
        chinese_count = len(re.findall(r'[\u4e00-\u9fff]', content))
        chinese_ratio = chinese_count / max(len(content), 1)
        if chinese_ratio > 0.8:
            score += self.quality_config['high_chinese_ratio']
        
        # 标点正常性
        if self._has_normal_punctuation(content):
            score += self.quality_config['normal_punctuation']
        
        # 扣分项
        special_char_count = len(re.findall(r'[!@#$%^&*()_+=\[\]{}|\\:";\'<>?,./]', content))
        special_ratio = special_char_count / max(len(content), 1)
        if special_ratio > 0.2:
            score += self.quality_config['high_special_char_ratio']
        
        if char_count < 150:
            score += self.quality_config['too_short']
        
        # 目录痕迹
        if self._has_toc_trace(content):
            score += self.quality_config['toc_trace']
        
        # 重复文本
        if self._has_high_repetition(content):
            score += self.quality_config['high_repetition']
        
        return max(0.0, min(1.0, score))
    
    def _has_normal_punctuation(self, text: str) -> bool:
        """检查标点是否正常"""
        # 检查是否有合理的句号分布
        sentences = text.split('。')
        if len(sentences) < 2:
            return False
        
        # 平均句子长度
        avg_len = len(text) / len(sentences)
        return 10 <= avg_len <= 200
    
    def _has_toc_trace(self, text: str) -> bool:
        """检查是否有目录痕迹"""
        # 省略号密度
        if text.count('⋯') > 5:
            return True
        
        # 括号页码
        if len(re.findall(r'（\s*[\d!@#$%]+\s*）', text)) > 3:
            return True
        
        return False
    
    def _has_high_repetition(self, text: str) -> bool:
        """检查是否有高重复度"""
        # 简单检查：同一短语重复5次以上
        words = text[:100]  # 取前100字
        return text.count(words) > 5
    
    def save(self, chunks_data: List[dict], output_file: str) -> None:
        """保存带元数据的 chunks"""
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(chunks_data, f, ensure_ascii=False, indent=2)
        
        print(f"💾 已保存到: {output_path}")


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='元数据生成')
    parser.add_argument('--input', default='output/intermediate/chunks.json',
                        help='输入 chunks JSON')
    parser.add_argument('--output', default='output/intermediate/enriched_chunks.json',
                        help='输出带元数据的 chunks JSON')
    parser.add_argument('--config', default='config/config.yaml',
                        help='配置文件')
    
    args = parser.parse_args()
    
    # 加载 chunks
    with open(args.input, 'r', encoding='utf-8') as f:
        chunks_data = json.load(f)
    
    # 生成元数据
    generator = MetadataGenerator(args.config)
    enriched_chunks = generator.enrich(chunks_data)
    
    # 保存
    generator.save(enriched_chunks, args.output)


if __name__ == '__main__':
    main()
