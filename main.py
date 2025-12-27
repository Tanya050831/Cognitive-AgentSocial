#!/usr/bin/env python
# -*- coding: utf-8 -*-

import json
import time
import signal
import sys
import os
from typing import Dict, Any, List, Optional

from modules.speaker_selector import select_next_speaker
from modules.dialogue_gen import generate_dialogue
from modules.evaluator import parallel_evaluate_all_agents, evaluate_agent_reaction
from modules.logger import init_log_system, log_system_event, log_dialogue, generate_session_summary
from modules.api_server import start_api_server, stop_api_server
from utils.file_io import append_turn_to_history, load_conversation_history, load_agent, set_current_session_id
from config import SYSTEM_CONFIG


# 从配置文件加载参数
MAX_TURNS = SYSTEM_CONFIG["max_turns"]
TURN_DELAY = SYSTEM_CONFIG["turn_delay"]
DEBUG_MODE = SYSTEM_CONFIG["debug_mode"]
SAVE_INTERVAL = SYSTEM_CONFIG["save_interval"]
API_PORT = SYSTEM_CONFIG.get("api_port", 8000)  # 添加API端口配置，默认8000

# 全局状态
running = True
current_session_id = None
api_server_thread = None

def handle_interrupt(sig, frame):
    """处理中断信号"""
    global running
    print("\n收到中断信号，正在优雅地终止程序...")
    running = False

def print_header():
    """打印程序头信息"""
    print("=" * 60)
    print(" " * 10 + "Cognitive-AgentSocial 多智能体交互系统")
    print(" " * 20 + "v1.0")
    print("=" * 60)
    print("初始化系统...")

def create_session_id():
    """创建会话ID"""
    from datetime import datetime
    return datetime.now().strftime("%Y%m%d_%H%M%S")

def setup_session_dirs(session_id):
    """设置会话目录"""
    session_dir = f"sessions/{session_id}"
    if not os.path.exists(session_dir):
        os.makedirs(session_dir)
        os.makedirs(f"{session_dir}/logs")
        os.makedirs(f"{session_dir}/states")
    return session_dir

def init_system():
    """初始化系统"""
    global current_session_id, api_server_thread
    
    # 创建会话ID和目录
    current_session_id = create_session_id()
    session_dir = setup_session_dirs(current_session_id)
    
    # 设置全局会话ID
    set_current_session_id(current_session_id)
    
    # 初始化日志系统
    init_log_system()
    
    # 启动API服务器
    api_server_thread = start_api_server(API_PORT)
    
    # 记录系统启动事件
    log_system_event("system_start", {
        "config": SYSTEM_CONFIG,
        "message": "系统启动",
        "session_id": current_session_id,
        "api_port": API_PORT
    })
    
    print(f"系统初始化完成，会话ID: {current_session_id}")
    print(f"API服务器已启动，端口: {API_PORT}")
    print("-" * 60)

def save_system_state(turn_number):
    """保存系统状态"""
    if not current_session_id:
        return
        
    # 仅在指定的间隔保存状态
    if turn_number % SAVE_INTERVAL != 0:
        return
        
    print(f"保存系统状态... (轮次 {turn_number})")
    
    # 这里可以添加更多状态保存逻辑

def main_loop():
    """主循环，控制对话流程"""
    global current_session_id
    global running
    
    # 获取配置
    max_turns = SYSTEM_CONFIG["max_turns"]
    debug_mode = SYSTEM_CONFIG["debug_mode"]
    global TURN_DELAY
    TURN_DELAY = SYSTEM_CONFIG["turn_delay"]
    
    turn = 0
    
    try:
        while running and turn < max_turns:
            try:
                # 获取当前状态
                history = load_conversation_history()
                current_turn = history["current_turn"]
                turn = current_turn + 1
                
                print(f"\n[第 {turn} 轮对话]")
                
                # 1. 选择下一个发言人
                speaker_id, reason = select_next_speaker()
                speaker = load_agent(speaker_id)
                speaker_name = speaker["name"]
                
                if debug_mode:
                    print(f"选择 {speaker_name} 作为发言人。理由: {reason}")
                
                # 2. 生成对话
                dialogue = generate_dialogue(speaker_id)
                
                # 3. 添加到历史
                append_turn_to_history(speaker_id, dialogue)
                
                # 打印对话内容
                print(f"{speaker_name}: {dialogue}")
                
                # 4. 并行评估
                evaluation_results = parallel_evaluate_all_agents()

                if debug_mode and evaluation_results:
                    print("\n[情绪和认知变化]")
                    for result in evaluation_results:
                        agent_id = result["agent_id"]
                        agent = load_agent(agent_id)
                        agent_name = agent["name"]
                        changes = result["changes"]
                        
                        if "emotion" in changes:
                            print(f"- {agent_name} 情绪变化: {changes['emotion']}")
                        
                        if "social_perception" in changes:
                            for target_id, perception in changes["social_perception"].items():
                                target = load_agent(target_id)
                                target_name = target["name"]
                                print(f"- {agent_name} 对 {target_name} 的认知更新: {perception[:30]}...")
                
                # 定期保存系统状态
                save_system_state(turn)
                
                # 轮次间延迟
                time.sleep(TURN_DELAY)
                
            except KeyboardInterrupt:
                running = False
                break
            except Exception as e:
                import traceback
                error_trace = traceback.format_exc()
                error_message = f"主循环发生错误: {str(e)}\n{error_trace}"
                print(error_message)
                
                log_system_event("error", {
                    "message": f"主循环错误: {str(e)}",
                    "traceback": error_trace,
                    "turn": turn
                })
                
                # 休息一下，避免错误循环过快
                time.sleep(1)
        # 生成会话摘要
        # print_session_summary()
        
    except KeyboardInterrupt:
        print("\n收到中断信号，正在优雅地终止程序...")
        # print_session_summary()
    finally:
        # 停止API服务器
        stop_api_server()
        
        # 记录系统停止事件
        log_system_event("system_stop", {
            "message": "系统正常停止",
            "total_turns": turn,
            "session_id": current_session_id
        })

def print_session_summary():
    """打印会话摘要"""
    # 生成摘要
    summary = generate_session_summary()
    
    print("\n" + "=" * 60)
    print(" " * 15 + "会话摘要")
    print("-" * 60)
    print(f"总对话轮次: {summary['total_turns']}")
    print(f"会话ID: {current_session_id}")
    print(f"API访问地址: http://localhost:{API_PORT}/api/")
    print("-" * 60)
    
    # 打印每个智能体的情绪状态
    print("智能体情绪状态:")
    for agent_info in summary.get('agents_status', []):
        emotion = agent_info.get('emotion', 0)
        emotion_symbol = '😐'
        if emotion >= 3:
            emotion_symbol = '😄'
        elif emotion >= 1:
            emotion_symbol = '🙂'
        elif emotion <= -3:
            emotion_symbol = '😠'
        elif emotion <= -1:
            emotion_symbol = '😟'
            
        print(f"  {agent_info['name']}: {emotion_symbol} ({emotion})")

def main():
    """主函数"""
    # 注册信号处理
    signal.signal(signal.SIGINT, handle_interrupt)
    
    # 打印头信息
    print_header()
    
    # 初始化系统
    init_system()
    
    # 运行主循环
    main_loop()

if __name__ == "__main__":
    main() 