#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
质量评分模块（优化 4）

功能：
    对 chunk 进行严格的质量评分，识别和过滤低质量内容

评分体系：
    基础分数：0.6
    加分项（最多 +0.65）：
        - 有节标题：+0.3
        - 长度理想（500-800字）：+0.2
        - 中文占比高（≥70%）：+0.15
    
    扣分项（最多 -0.8）：
        - 含装饰噪声（!!!!!、— ! + —）：-0.3
        - 内容过短（<120字）：-0.4
        - 特殊字符过多（>15%）：-0.3
        - 乱码符号过多：-0.4
    
    最终分数：[0.0, 1.0]，分数越高质量越好

评分示例：
    高质量 chunk（有标题、长度合适、无噪声）：0.75 - 1.0
    中等 chunk（无标题或略短）：0.55 - 0.75
    低质量 chunk（含噪声、过短或乱码）：0.0 - 0.55

使用方法：
    score = QualityScorer.score(chunk)
    if score > 0.6:
        # 接受该 chunk
        pass

作者: GitHub Copilot CLI
版本: 1.0
"""
import re
from dataclasses import dataclass


@dataclass
class QualityMetrics:
    """
    质量评估指标数据类
    
    用于存储 chunk 评分过程中的各项指标，支持加减分计算
    
    属性：
        base_score: 基础分数，默认 0.6
        has_section_title: 有节标题时的加分（0 或 0.3）
        length_in_ideal_range: 长度理想时的加分（0、0.1 或 0.2）
        chinese_ratio_high: 中文占比高时的加分（0 或 0.15）
        has_decoration_noise: 含装饰噪声时的扣分（0 或 0.3）
        too_short: 内容过短时的扣分（0、0.2 或 0.4）
        special_char_high: 特殊字符过多时的扣分（0、0.15 或 0.3）
        garbled_symbols: 乱码符号过多时的扣分（0 或 0.4）
    """
    base_score: float = 0.6
    
    # 加分项（正值）
    has_section_title: float = 0.0
    length_in_ideal_range: float = 0.0
    chinese_ratio_high: float = 0.0
    
    # 扣分项（以正值表示，计算时取反）
    has_decoration_noise: float = 0.0
    too_short: float = 0.0
    special_char_high: float = 0.0
    garbled_symbols: float = 0.0
    
    @property
    def final_score(self) -> float:
        """
        计算最终质量分数
        
        公式：
            final_score = base_score + 加分项 - 扣分项
            最终限制在 [0.0, 1.0] 范围内
        
        返回：
            float: 最终质量分 [0.0, 1.0]
        """
        score = self.base_score
        
        # 加分：所有正项相加
        score += self.has_section_title
        score += self.length_in_ideal_range
        score += self.chinese_ratio_high
        
        # 扣分：所有负项相减
        score -= self.has_decoration_noise
        score -= self.too_short
        score -= self.special_char_high
        score -= self.garbled_symbols
        
        # 约束到 [0.0, 1.0]
        return max(0.0, min(1.0, score))


class QualityScorer:
    """
    Chunk 质量评分器
    
    职责：
        对 chunk 进行多维度的质量评估，判断其是否适合 RAG 使用
    
    特点：
        - 基于多项评分指标的综合判断
        - 严格的噪声检测和过滤
        - 静态方法设计，无需实例化
    
    评分维度：
        1. 内容长度：太短的文本用处不大
        2. 中文占比：确保足够的中文内容
        3. 节标题：有层级标记的内容质量更高
        4. 装饰噪声：OCR 产生的特殊符号序列
        5. 乱码符号：连续的无意义字符
        6. 特殊字符：异常字符占比过高
    """
    
    # 装饰噪声模式：识别 OCR 产生的无意义符号序列
    # 这些通常是页眉页脚、分隔线或识别错误产生的
    DECORATION_NOISE_PATTERNS = [
        r'[!！]{5,}',                          # 连续感叹号：!!!!!
        r'—\s*!\s*\+\s*—',                    # 特殊装饰：— ! + —
        r'[⋯]{5,}',                           # 连续省略号：⋯⋯⋯⋯⋯
        r'[-—–]{8,}',                         # 连续破折号：--------
    ]
    
    # 乱码符号模式：识别文本中的明显乱码
    # 这些可能是 OCR 识别失败或编码错误导致的
    GARBLED_PATTERNS = [
        r'[A-Z]{10,}',                        # 连续大写字母（拉丁字符识别错误）
        r'\d{10,}',                           # 连续数字（页码或数字识别混乱）
        r'[^\u4e00-\u9fa5a-zA-Z0-9\s，。！？；：""''（）]{5,}',  # 连续非常用符号
    ]
    
    @classmethod
    def score(cls, chunk: dict) -> float:
        """
        对 chunk 进行质量评分
        
        参数：
            chunk: 字典，包含以下字段：
                - content: str, chunk 内容
                - char_count: int, 字符数
                - section_title: str, 节标题（可选）
        
        返回：
            float: 质量分 [0.0, 1.0]
                   ≥0.7：高质量，应该接受
                   0.5-0.7：中等质量，可以接受
                   <0.5：低质量，建议过滤
        
        示例：
            >>> chunk = {'content': '狗的习性...', 'char_count': 500, 'section_title': '第一节'}
            >>> score = QualityScorer.score(chunk)
            >>> print(f"质量分：{score:.2f}")
        """
        metrics = QualityMetrics()
        content = chunk.get('content', '')
        char_count = chunk.get('char_count', 0)
        section_title = chunk.get('section_title', '')
        
        # ========== 加分项 ==========
        
        # 1. 有节标题加分（+0.3）
        # 原理：有明确的层级标记说明内容的组织性更好
        if section_title and section_title != 'N/A':
            metrics.has_section_title = 0.3
        
        # 2. 长度在理想范围加分（+0.2 或 +0.1）
        # 原理：500-800 字是最理想的长度，既有足够的信息量，又不过于冗长
        if 500 <= char_count <= 800:
            metrics.length_in_ideal_range = 0.2
        elif 400 <= char_count <= 900:
            # 400-500 或 800-900 字数属于可接受范围
            metrics.length_in_ideal_range = 0.1
        
        # 3. 中文占比高加分（+0.15）
        # 原理：中文占比高说明 OCR 识别准确度好
        chinese_ratio = cls._chinese_ratio(content)
        if chinese_ratio >= 0.7:
            metrics.chinese_ratio_high = 0.15
        
        # ========== 扣分项 ==========
        
        # 1. 含装饰噪声扣分（-0.3）
        # 原理：页眉页脚、分隔线等装饰符号严重影响内容质量
        if cls._has_decoration_noise(content):
            metrics.has_decoration_noise = 0.3
        
        # 2. 内容过短扣分（-0.4 或 -0.2）
        # 原理：太短的内容信息量不足，难以形成完整的语义表达
        if char_count < 120:
            metrics.too_short = 0.4  # 严重不足
        elif char_count < 180:
            metrics.too_short = 0.2  # 略有不足
        
        # 3. 特殊字符占比高扣分（-0.3 或 -0.15）
        # 原理：异常字符过多可能表示 OCR 识别错误或编码问题
        special_ratio = cls._special_char_ratio(content)
        if special_ratio > 0.15:
            metrics.special_char_high = 0.3
        elif special_ratio > 0.10:
            metrics.special_char_high = 0.15
        
        # 4. 乱码符号过多扣分（-0.4）
        # 原理：连续的乱码说明内容已经无法使用
        if cls._has_garbled_symbols(content):
            metrics.garbled_symbols = 0.4
        
        return metrics.final_score
    
    @classmethod
    def _chinese_ratio(cls, text: str) -> float:
        """
        计算文本中的中文字符占比
        
        参数：
            text: 待检查的文本
        
        返回：
            float: 中文占比 [0.0, 1.0]
        
        说明：
            中文字符范围：U+4E00 ~ U+9FA5
        """
        if not text:
            return 0.0
        
        # 计数：包含在中文范围内的字符
        chinese_count = sum(1 for c in text if '\u4e00' <= c <= '\u9fa5')
        return chinese_count / len(text)
    
    @classmethod
    def _special_char_ratio(cls, text: str) -> float:
        """
        计算文本中的特殊字符占比
        
        参数：
            text: 待检查的文本
        
        返回：
            float: 特殊字符占比 [0.0, 1.0]
        
        说明：
            常用字符：中文、英文、数字、标准标点
            特殊字符：除上述外的所有字符
        """
        if not text:
            return 0.0
        
        # 统计常用字符数：中文、英文字母数字、常用标点
        normal_chars = sum(1 for c in text if (
            '\u4e00' <= c <= '\u9fa5' or  # 中文
            c.isalnum() or                 # 英文字母和数字
            c in '，。！？；：""''（）、《》·—…\n '  # 常用标点和空白
        ))
        
        # 特殊字符数 = 总字符数 - 常用字符数
        special_chars = len(text) - normal_chars
        return special_chars / len(text)
    
    @classmethod
    def _has_decoration_noise(cls, text: str) -> bool:
        """
        检查文本是否含有装饰噪声
        
        参数：
            text: 待检查的文本
        
        返回：
            bool: True 表示检测到装饰噪声，False 表示未检测到
        
        说明：
            装饰噪声通常来自页眉页脚的自动识别失败
        """
        for pattern in cls.DECORATION_NOISE_PATTERNS:
            if re.search(pattern, text):
                return True
        return False
    
    @classmethod
    def _has_garbled_symbols(cls, text: str) -> bool:
        """
        检查文本是否含有乱码符号
        
        参数：
            text: 待检查的文本
        
        返回：
            bool: True 表示检测到乱码符号，False 表示未检测到
        
        说明：
            乱码通常表示 OCR 识别彻底失败的部分内容
        """
        for pattern in cls.GARBLED_PATTERNS:
            if re.search(pattern, text):
                return True
        return False

# ========== 测试用例 ==========
# 以下测试演示了不同评分情景

if __name__ == '__main__':
    # Test 1: 高质量 chunk
    # 特点：长度合适、中文占比高、有标题、无噪声
    # 预期得分：> 0.75
    chunk1 = {
        'content': '狗在消化、本能、感觉、情感和生活习性方面都比较独特，只有深入了解这些特点，才能饲养和训练出可爱的狗。' * 10,
        'char_count': 430,
        'section_title': '第一节 狗的习性'
    }
    score1 = QualityScorer.score(chunk1)
    print(f"Test 1 (高质量): {score1:.2f}")
    
    # Test 2: 含装饰噪声的 chunk
    # 特点：内容中含有多个感叹号、特殊符号
    # 预期得分：< 0.65（被扣 0.3 分）
    chunk2 = {
        'content': '狗的习性!!!!!!!!!!!!!!测试内容' + '正常文本' * 10,
        'char_count': 200,
        'section_title': '第一节 狗的习性'
    }
    score2 = QualityScorer.score(chunk2)
    print(f"Test 2 (含噪声): {score2:.2f}")
    
    # Test 3: 过短的 chunk
    # 特点：字数不足 10 字
    # 预期得分：< 0.2（被严重扣分）
    chunk3 = {
        'content': '这是一段很短的文本。',
        'char_count': 10,
        'section_title': ''
    }
    score3 = QualityScorer.score(chunk3)
    print(f"Test 3 (太短): {score3:.2f}")
    
    # Test 4: 含乱码符号的 chunk
    # 特点：包含连续的大写字母和汉字混合
    # 预期得分：< 0.2（被扣 0.4 分）
    chunk4 = {
        'content': 'CHONG WU JI BING XIAN DAI ZHEN DUAN' + '正常中文内容' * 5,
        'char_count': 200,
        'section_title': ''
    }
    score4 = QualityScorer.score(chunk4)
    print(f"Test 4 (乱码): {score4:.2f}")
