#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
小标题提取模块（优化 6）

功能：
    从 chunk 内容的开头提取小标题，用于提升 RAG 的细粒度查询能力

用途：
    在长文本中可能包含多个子话题，提取小标题能够：
    - 改进检索相关性（更精确的查询匹配）
    - 优化显示效果（在 UI 中展示层级结构）
    - 增强上下文理解（明确的话题切换点）

提取策略：
    1. 扫描 chunk 开头的前 5 行
    2. 检查是否符合小标题的多种格式：
       - 序号格式：一、二、三 或 1. 2. 或 (1) (2)
       - 疾病名格式：XXX病、XXX炎、XXX缺乏症
       - 纯短标题：2-8 字的无标点短句
    3. 返回第一个匹配的小标题，或 None

示例：
    chunk = "齿石\\n齿石是牙齿表面形成的..."
    subtopic = SubtopicExtractor.extract(chunk)  # 返回"齿石"

作者: GitHub Copilot CLI
版本: 1.0
"""
import re
from typing import Optional


class SubtopicExtractor:
    """
    Chunk 小标题提取器
    
    职责：
        识别和提取 chunk 中最开始出现的小标题
    
    特点：
        - 精确提取：多种格式匹配，减少误识别
        - 保守策略：只检查开头 5 行，避免过度提取
        - 无状态设计：静态方法，便于集成
    
    应用场景：
        - RAG 中二级检索：先检索 chunk，再在 chunk 中定位小标题
        - 文档结构分析：理解文本的层级组织
        - 内容摘要生成：提取主要话题作为摘要
    """
    
    # 小标题序号模式：识别各种标题编号格式
    SUBTOPIC_PATTERNS = [
        r'^[一二三四五六七八九十]+、\s*(.+)$',       # 中文序号：一、二、三
        r'^\d+[、.]\s*(.+)$',                         # 数字序号：1. 2. 或 1、2、
        r'^\(\d+\)\s*(.+)$',                          # 半角括号：(1) (2)
        r'^（\d+）\s*(.+)$',                          # 全角括号：（1）（2）
        r'^[①②③④⑤⑥⑦⑧⑨⑩]\s*(.+)$',               # 特殊序号：圆圈数字
    ]
    
    # 疾病名模式：识别以疾病命名的小标题
    # 这些是医学/兽医文献中常见的标题格式
    DISEASE_PATTERNS = [
        r'^(.{2,8})[病症炎]$',                       # XXX病、XXX症、XXX炎
        r'^(.{2,8})病毒感染$',                        # XXX病毒感染
        r'^(.{2,8})缺乏症$',                          # XXX缺乏症
    ]
    
    @classmethod
    def extract(cls, content: str, max_chars: int = 15) -> Optional[str]:
        """
        从 chunk 开头提取小标题
        
        提取流程：
            1. 按行分割内容
            2. 迭代检查前 5 行
            3. 依次匹配序号模式、疾病模式、纯短标题
            4. 返回第一个有效的小标题
        
        参数：
            content: chunk 的完整内容
            max_chars: 小标题的最大长度限制（默认 15 字）
        
        返回：
            Optional[str]: 提取到的小标题，或 None（未找到）
        
        说明：
            - 返回的小标题已经过 strip()，去除首尾空白
            - 只检查开头 5 行，避免误识别正文中间的标题
            - 空行会被跳过
        
        示例：
            >>> content = "齿石\\n齿石是牙齿表面形成的..."
            >>> SubtopicExtractor.extract(content)
            '齿石'
            
            >>> content = "一、犬的消化特征\\n狗的祖先虽被..."
            >>> SubtopicExtractor.extract(content)
            '犬的消化特征'
            
            >>> content = "正常段落文本，没有标题..."
            >>> SubtopicExtractor.extract(content)
            None
        """
        lines = content.split('\n')
        
        # 只检查开头的前 5 行（避免过度处理）
        for line in lines[:5]:
            line = line.strip()
            
            # 跳过空行
            if not line:
                continue
            
            # 跳过过长的行（明显不是标题）
            if len(line) > max_chars:
                continue
            
            # ===== 匹配 1: 序号模式 =====
            # 检查各种序号格式（一、、1.、(1) 等）
            for pattern in cls.SUBTOPIC_PATTERNS:
                match = re.match(pattern, line)
                if match:
                    # 提取括号中的内容（标题本体）
                    subtopic = match.group(1).strip()
                    # 验证长度
                    if 2 <= len(subtopic) <= max_chars:
                        return subtopic
            
            # ===== 匹配 2: 疾病名模式 =====
            # 识别医学文献中的疾病名（如"冠状病毒感染"）
            for pattern in cls.DISEASE_PATTERNS:
                match = re.match(pattern, line)
                if match:
                    # 疾病名模式直接返回整行（因为标题就是病名）
                    return line
            
            # ===== 匹配 3: 纯短标题 =====
            # 识别 2-8 字的无标点短句（如"齿石"、"口腔异物"）
            if 2 <= len(line) <= 8 and not line.endswith('。'):
                # 检查是否像标题：不包含逗号和句号（这些通常在段落中）
                if line.count('，') == 0 and line.count('。') == 0:
                    return line
        
        # 未找到任何小标题
        return None


# ========== 测试用例 ==========
# 演示各种小标题格式的识别

if __name__ == '__main__':
    test_cases = [
        # Test 1: 纯短标题（2-8 字）
        ("齿石\n齿石是牙齿表面...", "齿石"),
        
        # Test 2: 中文序号格式
        ("一、犬的消化特征\n狗的祖先...", "犬的消化特征"),
        
        # Test 3: 半角括号格式
        ("(1) 口腔异物\n异物卡在喉咙...", "口腔异物"),
        
        # Test 4: 疾病名格式
        ("冠状病毒感染\n冠状病毒引起的疾病...", "冠状病毒感染"),
        
        # Test 5: 无小标题的段落
        ("正常文本，没有小标题...", None),
    ]
    
    for i, (text, expected) in enumerate(test_cases, 1):
        subtopic = SubtopicExtractor.extract(text)
        status = "✓" if subtopic == expected else "✗"
        print(f"Test {i} ({status}): 提取到 '{subtopic}' (期望: '{expected}')")
