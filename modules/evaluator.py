#!/usr/bin/env python
# -*- coding: utf-8 -*-

import json
import concurrent.futures
from typing import Dict, Any, List, Tuple
from modules.llm_interface import call_llm, parse_json_response
from utils.file_io import load_agent, save_agent, load_all_agents, load_conversation_history, log_to_file, get_current_session_id
from utils.nlp_api import NLPEmotionAnalyzer
from config import EVALUATOR_CONFIG, PROMPTS
from modules.logger import log_emotion_analysis

# 从配置文件加载参数
TEMPERATURE = EVALUATOR_CONFIG["temperature"]
MAX_WORKERS = EVALUATOR_CONFIG["max_workers"]
EMOTION_THRESHOLD = EVALUATOR_CONFIG["emotion_threshold"]

# 创建NLP情感分析器实例
nlp_analyzer = NLPEmotionAnalyzer()

# 缓存最近的NLP分析结果，避免重复调用
nlp_result_cache = {}

def parallel_evaluate_all_agents() -> List[Dict[str, Any]]:
    """
    并行评估所有智能体对最新对话的反应
    
    Returns:
        评估结果列表
    """
    # 加载所有智能体和对话历史
    all_agents = load_all_agents()
    history = load_conversation_history()
    
    # 获取最新消息
    if not history["turns"]:
        # 没有对话，无需评估
        return []
    
    # 先获取最新消息的NLP情感分析结果，只调用一次API
    latest_turn = history["turns"][-1]
    latest_message = latest_turn["message"]
    latest_message_key = f"{latest_turn['turn']}:{latest_message[:50]}"
    
    # 检查是否已缓存该消息的分析结果
    global nlp_result_cache
    if latest_message_key not in nlp_result_cache:
        # 如果没有缓存，则调用API获取分析结果
        nlp_emotion_result = nlp_analyzer.get_formatted_result(latest_message)
        # 缓存结果
        nlp_result_cache = {latest_message_key: nlp_emotion_result}
        # 只保留最新的一条缓存，避免内存占用过多
    else:
        print(f"使用缓存的NLP分析结果，消息: {latest_message[:30]}...")
    
    # 使用线程池并行评估
    evaluation_results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        # 为每个智能体创建评估任务，传入缓存的NLP分析结果
        future_to_agent = {
            executor.submit(evaluate_agent_reaction, agent_id, all_agents, history, nlp_result_cache[latest_message_key]): agent_id
            for agent_id in all_agents.keys()
        }
        
        # 收集结果
        for future in concurrent.futures.as_completed(future_to_agent):
            agent_id = future_to_agent[future]
            try:
                result = future.result()
                if result:  # 如果有变化
                    evaluation_results.append({
                        "agent_id": agent_id,
                        "changes": result
                    })
            except Exception as e:
                print(f"评估智能体 {agent_id} 时出错: {str(e)}")
    
    return evaluation_results

def evaluate_agent_reaction(agent_id: str, all_agents: Dict[str, Dict[str, Any]], history: Dict[str, Any], nlp_emotion_result: str) -> Dict[str, Any]:
    """
    评估单个智能体对最新对话的反应
    
    Args:
        agent_id: 智能体ID
        all_agents: 所有智能体数据
        history: 对话历史
        nlp_emotion_result: 预先获取的NLP情感分析结果
        
    Returns:
        情绪和社交认知的变化
    """
    # 获取当前智能体
    agent = all_agents[agent_id]
    
    # 获取最新消息
    latest_turn = history["turns"][-1]
    latest_speaker_id = latest_turn["speaker_id"]
    
    # 如果是自己说的话，不需要评估情绪变化
    if latest_speaker_id == agent_id:
        return {}
    
    # 输出NLP情感分析结果
    print(f"\n=== NLP情感分析结果（{agent['name']}）===\n{nlp_emotion_result}\n=====================\n")

    # 构建评估提示词，使用传入的NLP分析结果
    prompt = build_evaluation_prompt(agent, history)
    
    # 调用LLM进行评估
    llm_response = call_llm(prompt, temperature=TEMPERATURE)
    print(f"\n=== 大模型情绪评估原始结果（{agent['name']}）===\n{llm_response}\n========================\n")

    # 日志：记录对话和情感分析结果
    turn_data = history["turns"][-1]
    log_emotion_analysis(turn_data, nlp_emotion_result, llm_response)
    
    # 解析评估结果
    changes = parse_json_response(llm_response)
    
    # 验证结果合理性
    changes = validate_changes(agent, changes)
    
    # 如果有变化，更新智能体状态
    if changes:
        update_agent(agent_id, changes)
        # 记录变化日志
        log_changes(agent_id, agent["name"], changes, latest_turn)
    
    return changes
'''
def build_evaluation_prompt(agent: Dict[str, Any], history: Dict[str, Any], nlp_emotion_result: str) -> str:
    """构建评估提示词"""
    
    # 提取对话历史
    all_turns = history["turns"]
    recent_turns = all_turns[-10:] if len(all_turns) > 10 else all_turns
    latest_turn = all_turns[-1]
    
    # 构建完整对话历史文本
    full_history_text = ""
    for turn in all_turns:
        speaker_name = turn["speaker_name"]
        message = turn["message"]
        full_history_text += f"{speaker_name}: {message}\n"
    
    # 构建最新消息文本（用于last_message参数）
    latest_message = f"{latest_turn['speaker_name']}: {latest_turn['message']}"
    
    # 使用全局提示词模板
    prompt_template = PROMPTS["evaluation"]
    
    # 替换变量 - 使用完整对话历史
    prompt = prompt_template.format(
        agent_json=json.dumps(agent, ensure_ascii=False, indent=2),
        full_history=full_history_text,
        last_message=latest_message,
        nlp_emotion_result=nlp_emotion_result
    )
    
    return prompt
'''
def build_evaluation_prompt(agent: Dict[str, Any], history: Dict[str, Any]) -> str:
    """构建评估提示词（不传递NLP分析结果给LLM）"""
    all_turns = history["turns"]
    latest_turn = all_turns[-1]
    full_history_text = ""
    for turn in all_turns:
        speaker_name = turn["speaker_name"]
        message = turn["message"]
        full_history_text += f"{speaker_name}: {message}\n"
    latest_message = f"{latest_turn['speaker_name']}: {latest_turn['message']}"
    prompt_template = PROMPTS["evaluation"]

    # 不再传递 nlp_emotion_result
    prompt = prompt_template.format(
        agent_json=json.dumps(agent, ensure_ascii=False, indent=2),
        full_history=full_history_text,
        last_message=latest_message
        # 不传 nlp_emotion_result
    )
    return prompt

def validate_changes(agent: Dict[str, Any], changes: Dict[str, Any]) -> Dict[str, Any]:
    """验证评估结果的合理性"""
    
    validated_changes = {}
    
    # 验证情绪变化
    if "emotion" in changes:
        new_emotion = changes["emotion"]
        
        # 确保情绪在有效范围内
        if isinstance(new_emotion, (int, float)):
            new_emotion = max(-5, min(5, new_emotion))  # 限制在 -5 到 5 的范围内
            
            # 只有当情绪确实变化且变化大于阈值时才记录
            if abs(new_emotion - agent["emotion"]) >= EMOTION_THRESHOLD:
                validated_changes["emotion"] = new_emotion
    
    # 验证社交认知变化
    if "social_perception" in changes and isinstance(changes["social_perception"], dict):
        validated_social_perception = {}
        
        for target_id, new_perception in changes["social_perception"].items():
            # 确保目标ID有效
            if target_id in ["001", "002", "003", "004", "005"]:
                # 确保不是对自己的认知
                if target_id != agent["id"]:
                    # 确保认知描述是有效的字符串
                    if isinstance(new_perception, str) and new_perception.strip():
                        # 只有当认知确实变化时才记录
                        old_perception = agent["social_perception"].get(target_id, "")
                        if new_perception != old_perception:
                            validated_social_perception[target_id] = new_perception
        
        if validated_social_perception:
            validated_changes["social_perception"] = validated_social_perception
    
    return validated_changes

def update_agent(agent_id: str, changes: Dict[str, Any]) -> None:
    """更新智能体状态"""
    
    # 加载最新的智能体数据
    agent = load_agent(agent_id)
    
    # 应用情绪变化
    if "emotion" in changes:
        old_emotion = agent["emotion"]
        agent["emotion"] = changes["emotion"]
        print(f"智能体 {agent['name']} 情绪从 {old_emotion} 变为 {agent['emotion']}")
    
    # 应用社交认知变化
    if "social_perception" in changes:
        for target_id, new_perception in changes["social_perception"].items():
            old_perception = agent["social_perception"].get(target_id, "")
            agent["social_perception"][target_id] = new_perception
            
            target_agent = load_agent(target_id)
            print(f"智能体 {agent['name']} 对 {target_agent['name']} 的认知更新: {new_perception[:30]}...")
    
    # 保存更新后的智能体数据
    save_agent(agent_id, agent)

def log_changes(agent_id: str, agent_name: str, changes: Dict[str, Any], trigger_message: Dict[str, Any]) -> None:
    """记录情绪和认知变化到日志"""
    
    # 记录情绪变化
    if "emotion" in changes:
        from modules.logger import log_emotion_change
        
        # 获取智能体当前情绪（变化后）
        agent = load_agent(agent_id)
        old_emotion = agent["emotion"] - (changes["emotion"] - agent["emotion"])  # 计算变化前的情绪
        
        log_emotion_change(
            agent_id=agent_id,
            agent_name=agent_name,
            old_emotion=old_emotion,
            new_emotion=agent["emotion"],
            trigger_message=trigger_message
        )
    
    # 记录认知变化
    if "social_perception" in changes:
        from modules.logger import log_perception_change
        
        log_perception_change(
            agent_id=agent_id,
            agent_name=agent_name,
            changes=changes,
            trigger_message=trigger_message
        ) 