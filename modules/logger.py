#!/usr/bin/env python
# -*- coding: utf-8 -*-

import json
import os
from datetime import datetime
from typing import Dict, Any, List, Optional

from utils.file_io import log_to_file, get_current_session_id, load_agent, load_conversation_history, load_all_agents

def init_log_system() -> None:
    """初始化日志系统，确保日志目录存在"""
    session_id = get_current_session_id()
    if not session_id:
        raise ValueError("当前会话ID未设置")
    
    log_types = ["system", "dialogue", "emotion", "perception", "nlp_api"]
    
    # 确保会话日志目录存在
    log_dir = f"sessions/{session_id}/logs"
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
    
    # 为每种日志类型创建空文件（如果不存在）
    for log_type in log_types:
        log_file = f"{log_dir}/{log_type}_logs.json"
        if not os.path.exists(log_file):
            with open(log_file, 'w', encoding='utf-8') as f:
                json.dump([], f)
                
    print("日志系统初始化完成")

def log_system_event(event_type: str, details: Dict[str, Any]) -> None:
    """
    记录系统事件日志
    
    Args:
        event_type: 事件类型
        details: 事件详情
    """
    log_entry = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "event_type": event_type,
        "details": details
    }
    
    log_to_file("system", log_entry)

def log_emotion_analysis(turn_data: Dict[str, Any], nlp_result: str, llm_result: str, session_id=None) -> None:
    """
    记录对话内容及NLP和LLM情感分析结果到日志
    """
    log_entry = {
        "turn": turn_data,
        "nlp_emotion": nlp_result,
        "llm_emotion": llm_result
    }
    log_to_file("emotion_analysis", log_entry, session_id)
    
def log_dialogue(turn_data: Dict[str, Any]) -> None:
    """
    记录对话日志
    
    Args:
        turn_data: 对话轮次数据
    """
    log_entry = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "turn": turn_data["turn"],
        "speaker_id": turn_data["speaker_id"],
        "speaker_name": turn_data["speaker_name"],
        "message": turn_data["message"]
    }
    
    log_to_file("dialogue", log_entry)

def log_emotion_change(agent_id: str, agent_name: str, old_emotion: float, new_emotion: float, trigger_message: Dict[str, Any]) -> None:
    """
    记录情绪变化日志
    
    Args:
        agent_id: 智能体ID
        agent_name: 智能体名称
        old_emotion: 变化前的情绪值
        new_emotion: 变化后的情绪值
        trigger_message: 触发变化的消息
    """
    log_entry = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "agent_id": agent_id,
        "agent_name": agent_name,
        "old_emotion": old_emotion,
        "new_emotion": new_emotion,
        "change": new_emotion - old_emotion,
        "trigger": {
            "turn": trigger_message["turn"],
            "speaker_id": trigger_message["speaker_id"],
            "speaker_name": trigger_message["speaker_name"],
            "message": trigger_message["message"]
        }
    }
    
    log_to_file("emotion", log_entry)

def log_perception_change(agent_id: str, agent_name: str, changes: Dict[str, Any], trigger_message: Dict[str, Any]) -> None:
    """
    记录社交认知变化日志
    
    Args:
        agent_id: 智能体ID
        agent_name: 智能体名称
        changes: 变化内容
        trigger_message: 触发变化的消息
    """
    log_entry = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "agent_id": agent_id,
        "agent_name": agent_name,
        "changes": changes,
        "trigger": {
            "turn": trigger_message["turn"],
            "speaker_id": trigger_message["speaker_id"],
            "speaker_name": trigger_message["speaker_name"],
            "message": trigger_message["message"]
        }
    }
    
    log_to_file("perception", log_entry)

def log_nlp_api_call(text: str, request_data: Dict[str, Any], response_data: Dict[str, Any], scene: str = "talk") -> None:
    """
    记录NLP API调用的请求和响应
    
    Args:
        text: 分析的文本内容
        request_data: 请求数据
        response_data: 响应数据
        scene: 场景类型
    """
    log_entry = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "text": text,
        "scene": scene,
        "request": request_data,
        "response": response_data,
        "status": "success" if "error" not in response_data and "error_code" not in response_data else "error"
    }
    
    # 如果响应中包含错误信息，添加到日志中
    if "error" in response_data:
        log_entry["error_message"] = response_data["error"]
    elif "error_code" in response_data:
        log_entry["error_message"] = response_data.get("error_msg", "未知错误")
    
    log_to_file("nlp_api", log_entry)

def generate_session_summary() -> Dict[str, Any]:
    """生成会话摘要"""
    current_session_id = get_current_session_id()
    if not current_session_id:
        return {"error": "当前会话ID未设置"}
    
    # 加载对话历史
    try:
        history = load_conversation_history()
    except Exception as e:
        return {"error": f"加载对话历史失败: {str(e)}"}
    
    # 基本统计
    total_turns = history["current_turn"]
    
    # 发言统计
    speaker_counts = {}
    for agent_id, stats in history["statistics"].items():
        speaker_counts[agent_id] = stats["count"]
    
    # 情绪变化统计
    emotion_changes = {
        "counts": {},
        "avg_magnitude": {}
    }
    
    # 社交认知变化统计
    perception_changes = {}
    
    # 尝试加载情绪和认知日志
    try:
        emotion_logs = load_logs("emotion")
        for log in emotion_logs:
            agent_id = log.get("agent_id")
            if agent_id:
                emotion_changes["counts"][agent_id] = emotion_changes["counts"].get(agent_id, 0) + 1
                
                # 计算变化幅度
                old_value = log.get("old_value", 0)
                new_value = log.get("new_value", 0)
                magnitude = abs(new_value - old_value)
                
                # 更新平均幅度
                current_count = emotion_changes["counts"][agent_id]
                current_avg = emotion_changes["avg_magnitude"].get(agent_id, 0)
                new_avg = ((current_avg * (current_count - 1)) + magnitude) / current_count
                emotion_changes["avg_magnitude"][agent_id] = new_avg
    except:
        # 如果加载失败，使用空数据
        pass
    
    try:
        perception_logs = load_logs("perception")
        for log in perception_logs:
            agent_id = log.get("agent_id")
            if agent_id:
                perception_changes[agent_id] = perception_changes.get(agent_id, 0) + 1
    except:
        # 如果加载失败，使用空数据
        pass
    
    # 获取当前智能体状态
    agents_status = []
    try:
        all_agents = load_all_agents()
        for agent_id, agent in all_agents.items():
            agents_status.append({
                "id": agent_id,
                "name": agent["name"],
                "emotion": agent["emotion"],
                "traits": agent["traits"]
            })
    except Exception as e:
        print(f"获取智能体状态失败: {str(e)}")
    
    # 生成摘要并保存
    summary = {
        "session_id": current_session_id,
        "total_turns": total_turns,
        "speaker_counts": speaker_counts,
        "emotion_changes": emotion_changes,
        "perception_changes": perception_changes,
        "agents_status": agents_status,
        "timestamp": import_datetime_now()
    }
    
    # 保存摘要
    save_summary(summary)
    
    return summary 

def load_logs(log_type: str) -> List[Dict[str, Any]]:
    """加载指定类型的日志
    
    Args:
        log_type: 日志类型
        
    Returns:
        日志列表
    """
    global current_session_id
    if not current_session_id:
        return []
    
    log_file = f"sessions/{current_session_id}/logs/{log_type}_logs.json"
    
    if not os.path.exists(log_file):
        return []
    
    try:
        with open(log_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (json.JSONDecodeError, FileNotFoundError):
        return []

def save_summary(summary: Dict[str, Any]) -> None:
    """保存会话摘要
    
    Args:
        summary: 摘要数据
    """
    global current_session_id
    if not current_session_id:
        return
    
    # 保存摘要到会话目录
    summary_file = f"sessions/{current_session_id}/session_summary.json"
    with open(summary_file, 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
        
def import_datetime_now() -> str:
    """获取当前时间字符串"""
    from datetime import datetime
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S") 