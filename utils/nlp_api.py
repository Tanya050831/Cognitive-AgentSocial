#!/usr/bin/env python
# -*- coding: utf-8 -*-

import requests
import json
import os
from typing import Dict, Any

# 检查是否可以导入logger模块
try:
    from modules.logger import log_nlp_api_call
    HAS_LOGGER = True
except ImportError:
    HAS_LOGGER = False

class NLPEmotionAnalyzer:
    """百度NLP情感分析API接口封装类"""
    
    def __init__(self, api_key: str = None, api_secret: str = None):
        """
        初始化NLP情感分析器
        
        Args:
            api_key: 百度API的client_id
            api_secret: 百度API的client_secret
        """
        # 优先使用显式入参，否则从环境变量读取，避免把密钥硬编码在仓库
        self.api_key = api_key or os.getenv("BAIDU_NLP_API_KEY", "")
        self.api_secret = api_secret or os.getenv("BAIDU_NLP_API_SECRET", "")
        self.base_url = "https://aip.baidubce.com/rpc/2.0/nlp/v1/emotion"
        self.access_token = self._get_access_token()
        
    def _get_access_token(self) -> str:
        """获取百度API的access_token"""
        # 获取token的URL
        url = f"https://aip.baidubce.com/oauth/2.0/token?grant_type=client_credentials&client_id={self.api_key}&client_secret={self.api_secret}"
        
        try:
            response = requests.get(url)
            if response.status_code == 200:
                result = response.json()
                if "access_token" in result:
                    print(f"成功获取access_token: {result['access_token'][:10]}...")
                    return result["access_token"]
            
            print(f"获取access_token失败: {response.text}")
            return ""
        except Exception as e:
            print(f"获取access_token出错: {str(e)}")
            return ""
    
    def analyze_emotion(self, text: str, scene: str = "talk") -> Dict[str, Any]:
        """
        分析文本情感
        
        Args:
            text: 待分析的文本内容
            scene: 场景类型，可选值：default, talk, task, customer_service
            
        Returns:
            情感分析结果的字典
        """
        if not text:
            result = {"error": "文本内容为空"}
            # 记录API调用日志（空文本错误）
            if HAS_LOGGER:
                request_data = {"text": text, "scene": scene}
                log_nlp_api_call(text, request_data, result, scene)
            return result
            
        try:
            # 检查access_token是否有效
            if not self.access_token:
                result = {"error": "无效的access_token"}
                # 记录API调用日志（无效token错误）
                if HAS_LOGGER:
                    request_data = {"text": text, "scene": scene}
                    log_nlp_api_call(text, request_data, result, scene)
                return result
            
            headers = {
                "Content-Type": "application/json"
            }
            
            data = {
                "text": text,
                "scene": scene
            }
            
            # 构建带有access_token的URL
            url = f"{self.base_url}?access_token={self.access_token}"
            
            # 创建请求数据的副本用于日志记录（避免修改原始数据）
            request_data = {
                "url": url,
                "headers": dict(headers),
                "data": dict(data)
            }
            
            response = requests.post(
                url, 
                headers=headers,
                data=json.dumps(data)
            )
            
            if response.status_code == 200:
                result = response.json()
                # 记录成功的API调用
                if HAS_LOGGER:
                    log_nlp_api_call(text, request_data, result, scene)
                return result
            else:
                result = {
                    "error": f"API请求失败，状态码: {response.status_code}",
                    "response": response.text
                }
                # 记录失败的API调用
                if HAS_LOGGER:
                    log_nlp_api_call(text, request_data, result, scene)
                return result
                
        except Exception as e:
            result = {"error": f"分析过程出错: {str(e)}"}
            # 记录异常情况
            if HAS_LOGGER:
                request_data = {"text": text, "scene": scene}
                log_nlp_api_call(text, request_data, result, scene)
            return result
    
    def get_formatted_result(self, text: str) -> str:
        """
        获取格式化的情感分析结果，用于提示词
        
        Args:
            text: 待分析的文本
            
        Returns:
            格式化的情感分析结果字符串
        """
        result = self.analyze_emotion(text)
        
        if "error" in result:
            return f"分析失败: {result['error']}"
            
        if "error_code" in result:
            return f"分析失败: {result.get('error_msg', '未知错误')}"
            
        try:
            formatted = "情感分析结果:\n"
            
            # 添加一级情感分类
            items = result.get("items", [])
            if not items:
                return "分析结果为空"
                
            main_emotion = items[0]
            emotion_map = {
                "pessimistic": "负向情绪",
                "neutral": "中性情绪",
                "optimistic": "正向情绪"
            }
            
            formatted += f"- 一级情感: {emotion_map.get(main_emotion['label'], main_emotion['label'])} (置信度: {main_emotion['prob']:.2f})\n"
            
            # 添加二级情感分类
            subitems = main_emotion.get("subitems", [])
            if subitems:
                subitem = subitems[0]
                emotion_detail_map = {
                    "angry": "愤怒",
                    "disgusting": "厌恶",
                    "fearful": "恐惧",
                    "sad": "悲伤",
                    "happy": "愉快",
                    "like": "喜爱",
                    "thankful": "感谢",
                    "complaining": "抱怨"
                }
                
                formatted += f"- 二级情感: {emotion_detail_map.get(subitem['label'], subitem['label'])} (置信度: {subitem['prob']:.2f})\n"
                
                # 添加参考回复(如果有)
                if "replies" in subitem and subitem["replies"]:
                    formatted += f"- 参考回复: {subitem['replies'][0]}\n"
                    
            return formatted
            
        except Exception as e:
            return f"格式化结果出错: {str(e)}" 