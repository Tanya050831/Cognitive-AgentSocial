#!/usr/bin/env python
# -*- coding: utf-8 -*-

import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs
import threading
import time
import re
from utils.file_io import get_current_session_id, load_conversation_history, load_agent, load_all_agents

# 全局变量
current_session_id = None
server_instance = None

class APIHandler(BaseHTTPRequestHandler):
    """处理API请求的HTTP处理器"""
    
    def do_GET(self):
        """处理GET请求"""
        try:
            # 解析URL
            url = urlparse(self.path)
            path = url.path
            query = parse_qs(url.query)
            
            # 添加CORS头
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Access-Control-Allow-Methods', 'GET, OPTIONS')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type')
            self.end_headers()
            
            # 路由处理
            if path == '/api/latest-session':
                self.handle_latest_session()
            elif path.startswith('/api/session/'):
                self.handle_session_data(path)
            else:
                self.send_error_response("未知的API路径")
                
        except Exception as e:
            self.send_error_response(f"处理请求时出错: {str(e)}")
    
    def do_OPTIONS(self):
        """处理OPTIONS请求（CORS预检）"""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
    
    def handle_latest_session(self):
        """处理获取最新会话ID的请求"""
        session_id = get_current_session_id()
        if not session_id:
            self.send_error_response("没有活动的会话")
            return
            
        response = {
            "status": "success",
            "sessionId": session_id
        }
        self.wfile.write(json.dumps(response).encode())
    
    def handle_session_data(self, path):
        """处理会话数据请求"""
        # 从路径中提取会话ID和数据类型
        match = re.match(r'/api/session/([^/]+)/([^/]+)', path)
        if not match:
            self.send_error_response("无效的会话数据请求路径")
            return
            
        session_id = match.group(1)
        data_type = match.group(2)
        
        if data_type == 'conversation':
            self.handle_conversation_data(session_id)
        elif data_type == 'agents':
            self.handle_agents_data(session_id)
        else:
            self.send_error_response(f"未知的数据类型: {data_type}")
    
    def handle_conversation_data(self, session_id):
        """处理对话数据请求"""
        try:
            # 加载对话历史
            conversation = load_conversation_history(session_id)
            self.wfile.write(json.dumps(conversation).encode())
        except Exception as e:
            self.send_error_response(f"加载对话历史失败: {str(e)}")
    
    def handle_agents_data(self, session_id):
        """处理智能体数据请求"""
        try:
            # 获取所有智能体状态（动态）
            agents = load_all_agents(session_id)
            agents_data = {}
            for agent_id, agent in agents.items():
                agents_data[agent_id] = {
                    'name': agent['name'],
                    'emotion': agent['emotion']
                }
            self.wfile.write(json.dumps(agents_data).encode())
        except Exception as e:
            self.send_error_response(f"加载智能体状态失败: {str(e)}")
    
    def send_error_response(self, message):
        """发送错误响应"""
        response = {
            "status": "error",
            "message": message
        }
        self.wfile.write(json.dumps(response).encode())

def start_api_server(port=8000):
    """启动API服务器"""
    global server_instance
    
    server_address = ('', port)
    server_instance = HTTPServer(server_address, APIHandler)
    
    print(f"API服务器启动在端口 {port}")
    server_thread = threading.Thread(target=server_instance.serve_forever)
    server_thread.daemon = True
    server_thread.start()
    
    return server_thread

def stop_api_server():
    """停止API服务器"""
    global server_instance
    if server_instance:
        server_instance.shutdown()
        print("API服务器已停止") 