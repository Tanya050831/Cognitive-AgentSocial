#!/usr/bin/env python
# -*- coding: utf-8 -*-

import json
from typing import Dict, Any, List, Tuple
from modules.llm_interface import call_llm, parse_json_response
from utils.file_io import load_all_agents, load_conversation_history, log_to_file, get_current_session_id
from config import SPEAKER_CONFIG, PROMPTS

# 从配置文件加载参数
MAX_SILENCE_ROUNDS = SPEAKER_CONFIG["max_silence_rounds"]
PARTICIPATION_RATIO = SPEAKER_CONFIG["participation_ratio"]
TEMPERATURE = SPEAKER_CONFIG["temperature"]
FORCE_BALANCE_AFTER = SPEAKER_CONFIG["force_balance_after"]

# 当前干预计数器
intervention_counter = 0

def select_next_speaker() -> Tuple[str, str]:
    """
    选择下一个发言人
    
    Returns:
        tuple: (speaker_id, reason)
    """
    global intervention_counter
    
    try:
        # 加载所有智能体和对话历史
        all_agents = load_all_agents()
        history = load_conversation_history()
        
        # 构建上下文数据
        context = build_selection_context(all_agents, history)
        
        # 检查是否需要干预以平衡发言
        need_intervention, intervention_data = check_for_intervention(history)
        
        # 如果连续干预超过阈值，则强制选择沉默最久的人
        if need_intervention:
            intervention_counter += 1
            if intervention_counter >= FORCE_BALANCE_AFTER:
                # 强制选择沉默最久的人
                speaker_id = max(history["silence_counter"].items(), key=lambda x: x[1])[0]
                speaker_name = all_agents[speaker_id]["name"]
                reason = f"强制平衡：连续{FORCE_BALANCE_AFTER}轮干预无效，选择沉默最久的人"
                
                # 重置干预计数器
                intervention_counter = 0
                
                # 记录选择日志
                log_to_file("system", {
                    "action": "speaker_selection",
                    "speaker_id": speaker_id,
                    "reason": reason,
                    "intervention_applied": "forced"
                })
                
                return speaker_id, reason
        else:
            # 重置干预计数器
            intervention_counter = 0
        
        # 调用LLM选择发言人
        if need_intervention:
            prompt = build_intervention_prompt(context, intervention_data)
        else:
            prompt = build_standard_prompt(context)
        
        # 调用LLM并解析结果
        print("准备调用LLM选择下一个发言人...")
        llm_response = call_llm(prompt, temperature=TEMPERATURE)
        print(f"LLM原始响应:\n{llm_response}")
        
        result = parse_json_response(llm_response)
        print(f"解析后的结果: {result}")
        
        if not result or "speaker_id" not in result:
            print(f"警告: LLM返回无效，启用回退策略")
            # 回退策略：如果LLM返回无效，选择沉默最久的人
            speaker_id = max(history["silence_counter"].items(), key=lambda x: x[1])[0]
            reason = "系统回退：LLM响应无效，自动选择沉默最久的人"
        else:
            speaker_id = result.get("speaker_id")
            reason = result.get("reason", "未提供理由")
        
        # 记录选择日志
        log_to_file("system", {
            "action": "speaker_selection",
            "speaker_id": speaker_id,
            "reason": reason,
            "intervention_applied": need_intervention
        })
        
        return speaker_id, reason
        
    except Exception as e:
        # 出现异常时的错误处理
        import traceback
        print(f"选择发言人时发生错误: {str(e)}")
        print(traceback.format_exc())
        
        # 回退策略：异常情况下随机选择一个智能体
        all_agents = load_all_agents()
        speaker_id = list(all_agents.keys())[0]  # 默认选第一个
        reason = f"错误恢复: 发生异常 '{str(e)}'，选择默认智能体"
        
        return speaker_id, reason

def build_selection_context(agents: Dict[str, Dict[str, Any]], history: Dict[str, Any]) -> Dict[str, Any]:
    """构建用于选择下一个发言人的上下文数据"""
    
    # 提取所有对话轮次（完整历史）
    all_turns = history["turns"]
    
    # 提取最近10轮对话（如果有）
    recent_turns = all_turns[-10:] if len(all_turns) > 0 else []
    
    # 最后一条消息
    last_message = recent_turns[-1] if recent_turns else None
    
    # 构建发言统计
    speaking_stats = {}
    for agent_id, stats in history["statistics"].items():
        if agent_id not in agents:
            continue  # 跳过不存在的agent
        speaking_stats[agent_id] = {
            "name": agents[agent_id]["name"],
            "total_turns": stats["count"],
            "last_turn": stats["last_turn"],
            "silence_rounds": history["silence_counter"][agent_id]
        }
    
    # 识别当前话题（简化实现）
    current_topic = "一般社交交流"  # 这里可以替换为更复杂的话题识别逻辑
    
    # 构建社交动态摘要
    social_dynamic = {
        "relationship_type": "2个老朋友",
        "atmosphere": "社交聚会",
        "location": "室内聚会场所"
    }
    
    # 计算参与度指标
    participation_metrics = calculate_participation_metrics(history["statistics"])
    
    # 返回完整上下文
    return {
        "agents": agents,                 # 所有智能体信息
        "full_history": all_turns,        # 完整对话历史
        "recent_turns": recent_turns,     # 最近10轮对话
        "last_message": last_message,     # 最新一条消息
        "speaker_stats": speaking_stats,  # 发言统计
        "current_topic": current_topic,   # 当前话题
        "social_dynamic": social_dynamic, # 社交动态
        "participation_balance": participation_metrics  # 参与度指标
    }

def calculate_participation_metrics(statistics: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    """计算对话参与度指标"""
    counts = [stats["count"] for stats in statistics.values()]
    
    if not counts or max(counts) == 0:
        return {
            "max_min_ratio": 1.0,
            "std_dev": 0.0,
            "balanced": True
        }
    
    max_count = max(counts)
    min_count = min(counts)
    
    # 避免除以零
    ratio = max_count / max(min_count, 1)
    
    # 计算标准差（简化）
    mean = sum(counts) / len(counts)
    variance = sum((c - mean) ** 2 for c in counts) / len(counts)
    std_dev = variance ** 0.5
    
    return {
        "max_min_ratio": ratio,
        "std_dev": std_dev,
        "balanced": ratio <= PARTICIPATION_RATIO
    }

def check_for_intervention(history: Dict[str, Any]) -> Tuple[bool, Dict[str, Any]]:
    """检查是否需要干预以平衡发言"""
    
    # 检查是否有人长时间未发言
    silence_issue = False
    silent_agents = []
    
    for agent_id, silence_count in history["silence_counter"].items():
        if silence_count >= MAX_SILENCE_ROUNDS:
            silence_issue = True
            silent_agents.append({
                "id": agent_id,
                "silence_count": silence_count
            })
    
    # 检查发言不平衡
    counts = [stats["count"] for stats in history["statistics"].values()]
    balance_issue = False
    imbalance_data = {}
    
    if counts and max(counts) > 0:
        max_count = max(counts)
        min_count = min(counts)
        ratio = max_count / max(min_count, 1)
        
        if ratio > PARTICIPATION_RATIO:
            balance_issue = True
            
            # 找出发言最多和最少的人
            max_speaker = None
            min_speaker = None
            
            for agent_id, stats in history["statistics"].items():
                if stats["count"] == max_count and max_speaker is None:
                    max_speaker = agent_id
                if stats["count"] == min_count and min_speaker is None:
                    min_speaker = agent_id
            
            imbalance_data = {
                "max_speaker": max_speaker,
                "min_speaker": min_speaker,
                "ratio": ratio
            }
    
    # 决定是否需要干预
    need_intervention = silence_issue or balance_issue
    
    intervention_data = {
        "silence_issue": silence_issue,
        "silent_agents": silent_agents,
        "balance_issue": balance_issue,
        "imbalance_data": imbalance_data
    }
    
    return need_intervention, intervention_data

def build_standard_prompt(context: Dict[str, Any]) -> str:
    """构建标准的发言人选择提示词"""
    
    # 提取必要的上下文数据
    agents_json = json.dumps(context["agents"], ensure_ascii=False)
    
    # 构建完整对话历史文本
    full_history_text = ""
    for turn in context["full_history"]:
        speaker_name = turn["speaker_name"]
        message = turn["message"]
        full_history_text += f"{speaker_name}: {message}\n"
    
    # 构建最近对话文本
    recent_turns_text = ""
    for turn in context["recent_turns"]:
        speaker_name = turn["speaker_name"]
        message = turn["message"]
        recent_turns_text += f"{speaker_name}: {message}\n"
    
    # 从全局提示词模板获取基础提示词
    prompt_template = PROMPTS["speaker_selection"]
    
    # 替换变量
    prompt = prompt_template.format(
        all_participants_json=agents_json,
        full_history=full_history_text,
        recent_turns=recent_turns_text
    )
    
    return prompt

def build_intervention_prompt(context: Dict[str, Any], intervention_data: Dict[str, Any]) -> str:
    """构建干预型发言人选择提示词"""
    
    # 先构建标准提示词
    prompt = build_standard_prompt(context)
    
    # 添加干预相关的特别注意事项
    intervention_notes = "\n== 特别注意 ==\n系统检测到以下需要特别关注的情况：\n"
    
    # 添加沉默问题提示
    if intervention_data["silence_issue"]:
        for agent in intervention_data["silent_agents"]:
            agent_id = agent["id"]
            agent_name = context["agents"][agent_id]["name"]
            silence_count = agent["silence_count"]
            intervention_notes += f"- {agent_name} 已连续 {silence_count} 轮未发言，请特别考虑其作为下一个发言者的可能性\n"
    
    # 添加不平衡问题提示
    if intervention_data["balance_issue"]:
        imbalance = intervention_data["imbalance_data"]
        max_speaker_id = imbalance["max_speaker"]
        min_speaker_id = imbalance["min_speaker"]
        max_speaker_name = context["agents"][max_speaker_id]["name"]
        min_speaker_name = context["agents"][min_speaker_id]["name"]
        ratio = imbalance["ratio"]
        intervention_notes += f"- 当前对话参与度不平衡，{max_speaker_name} 发言频率是 {min_speaker_name} 的 {ratio:.1f} 倍，建议考虑平衡参与度\n"
    
    intervention_notes += "\n请在保持对话自然流动的前提下，适当考虑上述因素。"
    
    # 添加到原始提示词末尾
    prompt += intervention_notes
    
    return prompt 