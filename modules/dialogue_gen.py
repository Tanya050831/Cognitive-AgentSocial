#!/usr/bin/env python
# -*- coding: utf-8 -*-

import json
from typing import Dict, Any, List
from modules.llm_interface import call_llm
from utils.file_io import load_agent, load_conversation_history, log_to_file, get_current_session_id
from config import DIALOGUE_CONFIG, PROMPTS

# 从配置文件加载参数
MAX_LENGTH = DIALOGUE_CONFIG["max_length"]
TEMPERATURE = DIALOGUE_CONFIG["temperature"]
RETRY_COUNT = DIALOGUE_CONFIG["retry_count"]

def generate_dialogue(speaker_id: str) -> str:
    """
    为指定的发言人生成对话内容
    
    Args:
        speaker_id: 发言人的ID
        
    Returns:
        生成的对话内容
    """
    # 加载发言人的智能体数据
    agent = load_agent(speaker_id)
    
    # 加载对话历史
    history = load_conversation_history()
    
    # 构建上下文
    context = build_dialogue_context(agent, history)
    
    # 构建提示词
    prompt = build_dialogue_prompt(agent, context)
    
    # 调用LLM生成对话
    attempts = 0
    dialogue = ""
    
    while attempts < RETRY_COUNT:
        response = call_llm(prompt, temperature=TEMPERATURE, max_tokens=MAX_LENGTH * 2)
        processed_dialogue = validate_and_process_dialogue(response)
        
        # 如果生成了有效内容，则使用它
        if processed_dialogue:
            dialogue = processed_dialogue
            break
            
        attempts += 1
    
    # 如果所有尝试都失败，使用备用响应
    if not dialogue:
        dialogue = generate_fallback_response(agent)
    
    # 记录生成日志
    log_to_file("dialogue", {
        "speaker_id": speaker_id,
        "speaker_name": agent["name"],
        "prompt_context": "对话生成提示词上下文",
        "generated_text": dialogue
    })
    
    return dialogue

def build_dialogue_context(agent: Dict[str, Any], history: Dict[str, Any]) -> Dict[str, Any]:
    """构建对话生成所需的上下文数据"""
    
    # 提取所有对话轮次（完整历史）
    all_turns = history["turns"]
    
    # 提取最近的10轮对话（如果有）
    recent_turns = all_turns[-10:] if len(all_turns) > 0 else []
    
    # 最后一条消息（如果有）
    last_message = recent_turns[-1] if recent_turns else None
    
    # 统计每个角色的发言情况
    speaker_stats = {}
    for agent_id, stats in history["statistics"].items():
        speaker_stats[agent_id] = stats["count"]
    
    return {
        "full_history": all_turns,       # 完整对话历史
        "recent_turns": recent_turns,    # 最近10轮对话
        "last_message": last_message,    # 最新一条消息
        "speaker_stats": speaker_stats   # 发言统计
    }

def build_dialogue_prompt(agent: Dict[str, Any], context: Dict[str, Any]) -> str:
    """构建对话生成提示词"""
    
    # 提取必要的智能体属性
    agent_id = agent["id"]
    agent_name = agent["name"]
    emotion = agent["emotion"]  # 获取当前情绪值
    traits = ", ".join(agent["traits"])
    
    # 构建完整对话历史文本
    full_history_text = ""
    for turn in context["full_history"]:
        speaker_name = turn["speaker_name"]
        message = turn["message"]
        full_history_text += f"{speaker_name}: {message}\n"
    
    # 最后一条消息（如果有）
    last_message_text = ""
    if context["last_message"]:
        last_speaker = context["last_message"]["speaker_name"]
        last_content = context["last_message"]["message"]
        last_message_text = f"{last_speaker}: {last_content}"
    
    # 使用全局提示词模板
    prompt_template = PROMPTS["dialogue_generation"]
    
    # 替换变量
    prompt = prompt_template.format(
        agent_json=json.dumps(agent, ensure_ascii=False, indent=2),
        emotion=emotion,  # 使用提取的情绪值
        traits=traits,
        full_history=full_history_text,
        last_message=last_message_text
    )
    
    return prompt

def validate_and_process_dialogue(response: str) -> str:
    """验证并处理生成的对话内容"""
    
    # 删除可能的人名前缀（例如 "张伟："）
    response = response.strip()
    colon_index = response.find("：")
    if colon_index > 0 and colon_index < 10:  # 假设人名不超过10个字符
        response = response[colon_index + 1:].strip()
    
    # 删除引号
    response = response.strip('"\'""''')
    
    # 长度限制
    if len(response) > MAX_LENGTH:  # 使用配置的最大长度
        response = response[:MAX_LENGTH] + "..."
    
    # 确保内容非空
    if not response.strip():
        return ""
    
    return response

def generate_fallback_response(agent: Dict[str, Any]) -> str:
    """在常规生成失败时生成备用响应"""
    
    # 根据角色特点生成简单的备用响应
    name = agent["name"]
    traits = agent["traits"]
    emotion = agent["emotion"]
    
    # 基于情绪状态选择响应
    if emotion <= -3:
        return f"我现在不太想说话，让我们换个话题吧。"
    elif emotion <= 0:
        return f"嗯...我想想怎么说比较合适。"
    elif emotion >= 3:
        return f"这真是个有趣的话题，我很喜欢我们的交流！"
    else:
        return f"好的，我明白了。" 