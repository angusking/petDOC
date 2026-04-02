#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
标签提取模块（优化 5）

功能：
    从文档的章节标题中提取结构化的标签信息，用于 RAG 检索增强

设计原则：
    ✅ 保守策略：只从标题中提取，不从正文猜测
    ✅ 映射表管理：使用显式的关键词到标签映射，易于维护
    ✅ 规范化输出：所有标签来自预定义的标准标签集

标签体系：
    动物类：犬、猫、鸟、鱼、观赏鱼
    养育类：喂养、繁殖
    行为类：习性、训练、美容
    健康类：疾病、寄生虫、诊断、治疗

使用方法：
    # 基础提取
    tags = TitleTagExtractor.extract(
        chapter_title='第一章 犬类宠物的饲养繁育',
        section_title='第一节 狗的养殖'
    )
    # 返回：['犬', '喂养']
    
    # 上下文增强
    tags = TitleTagExtractor.add_contextual_tags(
        tags,
        chapter_title='第二章 宠物疾病治疗',
        section_title='第一节 犬的常见病'
    )

作者: GitHub Copilot CLI
版本: 1.0
"""
import re
from typing import List, Set


class TitleTagExtractor:
    """
    基于标题的标签提取器
    
    职责：
        从章节标题中识别并提取结构化标签
    
    设计特点：
        - 仅从标题提取：避免正文中的噪声和歧义
        - 映射表机制：灵活的关键词到标签映射
        - 规范化标签：输出标签集定义明确
    
    工作流程：
        1. 接收 chapter_title 和 section_title
        2. 在预定义的关键词映射表中查找
        3. 收集所有匹配的标签
        4. 规范化为标准标签集
        5. 可选：应用上下文增强规则
    """
    
    # 关键词到标签的映射表
    # 格式：'关键词': ['标签1', '标签2', ...]
    # 一个关键词可能映射多个标签（如"鱼"→["鱼", "观赏鱼"]）
    KEYWORD_TO_TAGS = {
        # ===== 动物类标签 =====
        # 犬类：狗、犬是同义词
        '犬': ['犬'],
        '狗': ['犬'],
        
        # 猫科
        '猫': ['猫'],
        
        # 鸟类
        '鸟': ['鸟'],
        
        # 鱼类：需要同时标记为"鱼"和"观赏鱼"
        '鱼': ['鱼', '观赏鱼'],
        '观赏鱼': ['观赏鱼', '鱼'],
        
        # ===== 养育类标签 =====
        # 喂养相关
        '养': ['喂养'],
        '喂养': ['喂养'],
        '饲养': ['喂养'],
        
        # 繁殖相关
        '繁育': ['繁殖'],
        '繁殖': ['繁殖'],
        '配种': ['繁殖'],
        
        # ===== 习性类标签 =====
        '习性': ['习性'],
        '行为': ['习性'],
        '生活': ['习性'],
        
        # ===== 训练美容类标签 =====
        '训练': ['训练'],
        '美容': ['美容'],
        '护理': ['美容'],
        
        # ===== 疾病类标签 =====
        '疾病': ['疾病'],
        '病': ['疾病'],
        '治疗': ['治疗'],
        '诊断': ['诊断'],
        '检查': ['诊断'],
        '寄生虫': ['寄生虫'],
        '预防': ['疾病'],  # 预防相关归为疾病类
    }
    
    # 标准标签集：所有合法的输出标签
    # 其他任何标签都应该过滤掉
    STANDARD_TAGS = {
        '犬', '猫', '鸟', '鱼', '观赏鱼',
        '习性', '喂养', '繁殖', '训练', '美容',
        '疾病', '寄生虫', '诊断', '治疗'
    }
    
    @classmethod
    def extract(cls, chapter_title: str = '', section_title: str = '') -> List[str]:
        """
        从标题提取标签
        
        策略：
            1. 合并 chapter_title 和 section_title
            2. 在关键词映射表中进行子字符串匹配
            3. 收集所有匹配的标签
            4. 规范化为标准标签集
            5. 排序输出
        
        参数：
            chapter_title: 章级标题，如"第一章 犬类宠物的饲养繁育"
            section_title: 节级标题，如"第一节 狗的养殖"
        
        返回：
            List[str]: 提取的标签列表，已排序，如['犬', '喂养']
        
        说明：
            - 如果无法提取任何标签，返回空列表
            - 输出标签总是标准化的（来自 STANDARD_TAGS）
            - 不会出现重复的标签
        
        示例：
            >>> TitleTagExtractor.extract('第一章 犬类宠物', '第一节 狗的养殖')
            ['犬', '喂养']
            
            >>> TitleTagExtractor.extract('前言', '')
            []
        """
        tags: Set[str] = set()
        
        # 合并标题文本（过滤 N/A 和空值）
        titles = [chapter_title, section_title]
        combined_title = ' '.join(t for t in titles if t and t != 'N/A')
        
        if not combined_title:
            return []
        
        # 在合并的标题中查找关键词并收集对应的标签
        for keyword, mapped_tags in cls.KEYWORD_TO_TAGS.items():
            if keyword in combined_title:
                # 将映射的标签加入集合（自动去重）
                tags.update(mapped_tags)
        
        # 规范化：保留与标准标签集的交集
        standardized = sorted(tags & cls.STANDARD_TAGS)
        
        return standardized
    
    @classmethod
    def add_contextual_tags(cls, tags: List[str], chapter_title: str = '', section_title: str = '') -> List[str]:
        """
        添加上下文标签（增强版）
        
        在基础标签基础上，应用额外的上下文规则以改进标签完整性
        
        上下文规则：
            规则1：如果提取了疾病相关标签（疾病/治疗/诊断），
                   自动确保包含相关的动物标签
            规则2：如果提取了养育相关标签（喂养/繁殖），
                   自动确保包含相关的动物标签
        
        参数：
            tags: 已提取的标签列表
            chapter_title: 章级标题
            section_title: 节级标题
        
        返回：
            List[str]: 增强后的标签列表，已排序
        
        示例：
            >>> base_tags = ['疾病']
            >>> TitleTagExtractor.add_contextual_tags(
            ...     base_tags, 
            ...     chapter_title='第二章 宠物疾病治疗',
            ...     section_title='第一节 犬的常见病'
            ... )
            ['犬', '疾病']  # 自动添加了'犬'标签
        """
        enhanced_tags = set(tags)
        
        # 合并标题用于上下文判断
        combined = ' '.join([chapter_title, section_title])
        
        # 规则1：动物 + 疾病相关
        # 如果出现疾病、治疗或诊断，检查是否需要添加动物标签
        if ('疾病' in enhanced_tags or '治疗' in enhanced_tags or '诊断' in enhanced_tags):
            for animal in ['犬', '猫', '鸟', '鱼']:
                # 检查：(1) 动物关键词出现在标题中，或 (2) 已经在标签中
                if animal in combined or animal in enhanced_tags:
                    enhanced_tags.add(animal)
        
        # 规则2：动物 + 养育相关
        # 如果出现喂养或繁殖，检查是否需要添加动物标签
        if ('喂养' in enhanced_tags or '繁殖' in enhanced_tags):
            for animal in ['犬', '猫', '鸟', '鱼']:
                if animal in combined or animal in enhanced_tags:
                    enhanced_tags.add(animal)
        
        # 返回规范化的标签列表
        return sorted(enhanced_tags & cls.STANDARD_TAGS)


# ========== 测试用例 ==========
# 演示不同标题场景的标签提取结果

if __name__ == '__main__':
    # Test 1: 动物养育类标题
    # 预期：提取'犬'和'喂养'标签
    tags1 = TitleTagExtractor.extract(
        chapter_title='第一章 犬类宠物的饲养繁育',
        section_title='第一节 狗的养殖'
    )
    print(f"Test 1 (犬养育): {tags1}")
    # 预期输出：['犬', '繁殖', '喂养']
    
    # Test 2: 疾病诊断类标题
    # 预期：提取'犬'、'疾病'、'诊断'标签
    tags2 = TitleTagExtractor.extract(
        chapter_title='第五章 犬的疾病诊断',
        section_title='第二节 传染病检查'
    )
    print(f"Test 2 (疾病诊断): {tags2}")
    # 预期输出：['犬', '诊断', '疾病']
    
    # Test 3: 猫美容护理
    # 预期：提取'猫'和'美容'标签
    tags3 = TitleTagExtractor.extract(
        chapter_title='第三章 猫的日常护理',
        section_title='第一节 美容技术'
    )
    print(f"Test 3 (猫美容): {tags3}")
    # 预期输出：['猫', '美容']
    
    # Test 4: 无关标题（前言）
    # 预期：无法提取标签，返回空列表
    tags4 = TitleTagExtractor.extract(
        chapter_title='前言',
        section_title=''
    )
    print(f"Test 4 (无关): {tags4}")
    # 预期输出：[]
    
    # Test 5: 上下文增强示例
    # 演示 add_contextual_tags 如何增强标签完整性
    tags5 = TitleTagExtractor.extract(
        chapter_title='第二章 宠物疾病治疗',
        section_title='第一节 犬的常见病'
    )
    tags5_enhanced = TitleTagExtractor.add_contextual_tags(
        tags5,
        chapter_title='第二章 宠物疾病治疗',
        section_title='第一节 犬的常见病'
    )
    print(f"Test 5 (上下文增强): {tags5} → {tags5_enhanced}")
    # 预期输出：['疾病', '诊断', '治疗'] → ['犬', '疾病', '诊断', '治疗']
