#!/usr/bin/env python
# -*- coding: utf-8 -*-

import json
import os
import shutil
from typing import Dict, Any, List, Union

# 全局变量，存储当前会话ID
current_session_id = None

def set_current_session_id(session_id: str) -> None:
    """设置当前会话ID"""
    global current_session_id
    current_session_id = session_id

def get_current_session_id() -> str:
    """获取当前会话ID"""
    return current_session_id

def load_initial_agent(agent_id: str) -> Dict[str, Any]:
    """从agents目录加载初始智能体数据"""
    file_path = f"agents1/agent_{agent_id}.json"
    with open(file_path, 'r', encoding='utf-8') as f:
        return json.load(f)

def list_initial_agent_ids() -> List[str]:
    """扫描 agents1 目录，返回可用的智能体ID列表（如 ["001", "002", ...]）"""
    agents_dir = "agents1"
    if not os.path.isdir(agents_dir):
        return []
    agent_ids: List[str] = []
    for filename in os.listdir(agents_dir):
        if not filename.startswith("agent_") or not filename.endswith(".json"):
            continue
        # 期望格式 agent_001.json
        base = filename[len("agent_"):-len(".json")]
        if base.isdigit() and len(base) == 3:
            agent_ids.append(base)
    agent_ids.sort()
    return agent_ids

def load_agent(agent_id: str, session_id=None) -> Dict[str, Any]:
    """加载指定ID的智能体数据，从指定会话目录中读取
    
    Args:
        agent_id: 智能体ID
        session_id: 可选，会话ID。如果未指定，使用当前会话ID
    """
    # 如果未指定会话ID，使用当前会话ID
    if session_id is None:
        global current_session_id
        session_id = current_session_id
        
    if not session_id:
        raise ValueError("会话ID未指定且当前会话ID未设置")
    
    # 尝试从会话目录读取
    session_file_path = f"sessions/{session_id}/states/agent_{agent_id}.json"
    
    # 如果会话目录中不存在该文件，则从初始目录复制一份
    if not os.path.exists(session_file_path):
        # 确保目录存在
        os.makedirs(os.path.dirname(session_file_path), exist_ok=True)
        
        # 从初始目录加载并保存到会话目录
        agent_data = load_initial_agent(agent_id)
        save_agent(agent_id, agent_data, session_id)
        return agent_data
    
    # 从会话目录读取
    with open(session_file_path, 'r', encoding='utf-8') as f:
        return json.load(f)

def save_agent(agent_id: str, agent_data: Dict[str, Any], session_id=None) -> None:
    """保存智能体数据到会话目录
    
    Args:
        agent_id: 智能体ID
        agent_data: 智能体数据
        session_id: 可选，会话ID。如果未指定，使用当前会话ID
    """
    # 如果未指定会话ID，使用当前会话ID
    if session_id is None:
        global current_session_id
        session_id = current_session_id
        
    if not session_id:
        raise ValueError("会话ID未指定且当前会话ID未设置")
    
    # 确保目录存在
    session_dir = f"sessions/{session_id}/states"
    os.makedirs(session_dir, exist_ok=True)
    
    # 保存到会话目录
    file_path = f"{session_dir}/agent_{agent_id}.json"
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(agent_data, f, ensure_ascii=False, indent=2)

def load_all_agents(session_id=None) -> Dict[str, Dict[str, Any]]:
    """加载所有智能体数据
    
    Args:
        session_id: 可选，会话ID。如果未指定，使用当前会话ID
    """
    agents: Dict[str, Dict[str, Any]] = {}
    agent_ids = list_initial_agent_ids()
    for agent_id in agent_ids:
        agents[agent_id] = load_agent(agent_id, session_id)
    return agents

def init_conversation_history(session_id=None) -> Dict[str, Any]:
    """初始化新的对话历史
    
    Args:
        session_id: 可选，会话ID。如果未指定，使用当前会话ID
    """
    history_data = {
        "current_turn": 0,
        "turns": [],
        "statistics": {},
        "silence_counter": {}
    }
    
    # 初始化统计数据（根据 agents1 中的实际智能体）
    for agent_id in list_initial_agent_ids():
        history_data["statistics"][agent_id] = {
            "count": 0,
            "last_turn": 0
        }
        history_data["silence_counter"][agent_id] = 0
    
    # 保存新的历史记录
    save_conversation_history(history_data, session_id)
    return history_data

def load_conversation_history(session_id=None) -> Dict[str, Any]:
    """加载对话历史
    
    Args:
        session_id: 可选，会话ID。如果未指定，使用当前会话ID
    """
    # 如果未指定会话ID，使用当前会话ID
    if session_id is None:
        global current_session_id
        session_id = current_session_id
        
    if not session_id:
        raise ValueError("会话ID未指定且当前会话ID未设置")
    
    file_path = f"sessions/{session_id}/states/conversation.json"
    
    # 如果文件不存在，初始化一个新的历史记录
    if not os.path.exists(file_path):
        return init_conversation_history(session_id)
    
    with open(file_path, 'r', encoding='utf-8') as f:
        history = json.load(f)
    
    # 为简化版的历史记录恢复缺失的字段
    for turn in history["turns"]:
        # 如果缺少speaker_id字段，则尝试恢复
        if "speaker_id" not in turn:
            # 加载所有智能体以匹配姓名
            for agent_id in list_initial_agent_ids():
                agent = load_agent(agent_id, session_id)
                if agent["name"] == turn["speaker_name"]:
                    turn["speaker_id"] = agent_id
                    break
        
        # 如果缺少timestamp字段，添加一个空的（实际功能中不使用）
        if "timestamp" not in turn:
            turn["timestamp"] = ""
    
    return history

def save_conversation_history(history_data: Dict[str, Any], session_id=None) -> None:
    """保存对话历史
    
    Args:
        history_data: 历史数据
        session_id: 可选，会话ID。如果未指定，使用当前会话ID
    """
    # 如果未指定会话ID，使用当前会话ID
    if session_id is None:
        global current_session_id
        session_id = current_session_id
        
    if not session_id:
        raise ValueError("会话ID未指定且当前会话ID未设置")
    
    # 确保目录存在
    session_dir = f"sessions/{session_id}/states"
    os.makedirs(session_dir, exist_ok=True)
    
    # 创建简化版的历史数据，只保留turn、speaker_name和message字段
    simplified_history = {
        "current_turn": history_data["current_turn"],
        "turns": [],
        "statistics": history_data["statistics"],
        "silence_counter": history_data["silence_counter"]
    }
    
    # 只保留必要的字段
    for turn_data in history_data["turns"]:
        simplified_turn = {
            "turn": turn_data["turn"],
            "speaker_name": turn_data["speaker_name"],
            "message": turn_data["message"]
        }
        simplified_history["turns"].append(simplified_turn)
    
    # 保存简化版的历史数据
    file_path = f"{session_dir}/conversation.json"
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(simplified_history, f, ensure_ascii=False, indent=2)

def append_turn_to_history(speaker_id: str, message: str, session_id=None) -> None:
    """添加一个对话轮次到历史记录
    
    Args:
        speaker_id: 发言人ID
        message: 消息内容
        session_id: 可选，会话ID。如果未指定，使用当前会话ID
    """
    history = load_conversation_history(session_id)
    
    # 更新对话轮次
    current_turn = history["current_turn"] + 1
    history["current_turn"] = current_turn
    
    # 添加新消息（在内存中保留所有字段，包括speaker_id）
    turn_data = {
        "turn": current_turn,
        "speaker_id": speaker_id,
        "speaker_name": load_agent(speaker_id, session_id)["name"],
        "message": message,
        "timestamp": import_datetime_now()
    }
    history["turns"].append(turn_data)
    
    # 更新统计数据
    history["statistics"][speaker_id]["count"] += 1
    history["statistics"][speaker_id]["last_turn"] = current_turn
    
    # 更新沉默计数器
    for agent_id in history["silence_counter"]:
        if agent_id == speaker_id:
            history["silence_counter"][agent_id] = 0
        else:
            history["silence_counter"][agent_id] += 1
    
    # 保存更新后的历史
    save_conversation_history(history, session_id)

def import_datetime_now() -> str:
    """获取当前时间字符串"""
    from datetime import datetime
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def log_to_file(log_type: str, data: Dict[str, Any], session_id=None) -> None:
    """记录日志到指定类型的日志文件
    
    Args:
        log_type: 日志类型
        data: 日志数据
        session_id: 可选，会话ID。如果未指定，使用当前会话ID
    """
    # 如果未指定会话ID，使用当前会话ID
    if session_id is None:
        global current_session_id
        session_id = current_session_id
        
    if not session_id:
        raise ValueError("会话ID未指定且当前会话ID未设置")
    
    # 确保日志目录存在
    log_dir = f"sessions/{session_id}/logs"
    os.makedirs(log_dir, exist_ok=True)
    
    file_path = f"{log_dir}/{log_type}_logs.json"
    
    # 如果文件不存在，创建一个空的日志列表
    if not os.path.exists(file_path):
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump([], f)
    
    # 读取现有日志
    with open(file_path, 'r', encoding='utf-8') as f:
        logs = json.load(f)
    
    # 添加时间戳
    data["timestamp"] = import_datetime_now()
    
    # 添加新日志
    logs.append(data)
    
    # 保存更新后的日志
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(logs, f, ensure_ascii=False, indent=2)

def get_latest_session_id() -> str:
    """获取最新的会话ID"""
    sessions_dir = "sessions"
    if not os.path.exists(sessions_dir):
        return None
        
    # 获取所有会话目录
    session_dirs = [d for d in os.listdir(sessions_dir) 
                   if os.path.isdir(os.path.join(sessions_dir, d))]
    
    if not session_dirs:
        return None
        
    # 按照名称排序（会话ID是时间戳格式，所以按字母排序就是按时间排序）
    session_dirs.sort(reverse=True)
    
    return session_dirs[0] 