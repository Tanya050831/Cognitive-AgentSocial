#!/usr/bin/env python
# -*- coding: utf-8 -*-

import json
try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False
import time
import re
from typing import Dict, Any, List, Optional
from config import LLM_CONFIG

def call_llm(prompt: str, temperature: float = None, max_tokens: int = None) -> str:
    """
    调用大语言模型API
    
    Args:
        prompt: 提示词文本
        temperature: 温度参数，控制随机性
        max_tokens: 最大生成token数
        
    Returns:
        模型返回的文本响应
    """
    '''
    # 打印输入提示词
    print("\n=== LLM 输入提示词 ===\n")
    print(prompt)
    print("\n=== 提示词结束 ===\n")
    '''
    
    # 如果未启用或未配置API密钥，返回错误文本但不中断
    if not LLM_CONFIG.get("enabled", True):
        return "[LLM错误: 外部LLM已禁用]"
    if not LLM_CONFIG.get("api_key"):
        return "[LLM错误: 未配置API密钥]"
    if not HAS_REQUESTS:
        return "[LLM错误: requests未安装]"

    # 使用参数或默认值
    if temperature is None:
        temperature = LLM_CONFIG["temperature"]
    if max_tokens is None:
        max_tokens = LLM_CONFIG["max_tokens"]
    
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {LLM_CONFIG['api_key']}"
    }
    
    payload = {
        "model": LLM_CONFIG["model"],
        "messages": [{"role": "user", "content": prompt}],
        "temperature": temperature,
        "max_tokens": max_tokens
    }
    
    # 重试逻辑
    max_retries = 3
    retry_delay = 2  # 初始延迟秒数
    
    for attempt in range(max_retries):
        try:
            response = requests.post(
                LLM_CONFIG["api_url"],
                headers=headers,
                json=payload,
                timeout=LLM_CONFIG["timeout"]
            )
            response.raise_for_status()
            
            response_data = response.json()
            return response_data["choices"][0]["message"]["content"].strip()
        
        except requests.exceptions.Timeout:
            print(f"LLM API调用超时 (尝试 {attempt+1}/{max_retries})")
            if attempt < max_retries - 1:
                time.sleep(retry_delay)
                retry_delay *= 2  # 指数退避
            
        except requests.exceptions.RequestException as e:
            print(f"LLM API请求错误: {str(e)} (尝试 {attempt+1}/{max_retries})")
            if attempt < max_retries - 1:
                time.sleep(retry_delay)
                retry_delay *= 2
                
        except Exception as e:
            print(f"LLM API调用其他错误: {str(e)}")
            print(f"响应内容: {response.text if 'response' in locals() else 'N/A'}")
            break  # 其他错误不重试
    
    # 所有重试都失败
    return f"[LLM错误: API调用失败]"

def parse_json_response(response: str) -> Dict[str, Any]:
    """
    解析LLM返回的JSON格式响应
    
    Args:
        response: LLM响应文本，应为JSON格式
        
    Returns:
        解析后的JSON对象
    """
    try:
        # 处理可能的前后缀文本
        response = response.strip()
        
        # 尝试直接解析完整的响应
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            pass
        
        # 查找JSON的开始和结束位置
        start_idx = response.find('{')
        end_idx = response.rfind('}') + 1
        
        # 特殊处理：缺少左花括号但有右花括号的情况
        if start_idx == -1 and end_idx > 0:
            # 尝试添加左花括号并解析
            fixed_json = '{' + response[:end_idx]
            try:
                return json.loads(fixed_json)
            except json.JSONDecodeError:
                pass
        
        if start_idx >= 0 and end_idx > start_idx:
            json_str = response[start_idx:end_idx]
            try:
                return json.loads(json_str)
            except json.JSONDecodeError:
                # 可能是有换行符或格式问题，尝试修复
                try:
                    # 移除所有换行符和多余空格，保留必要的分隔符
                    cleaned_json = re.sub(r'[\n\r]+\s*', '', json_str)
                    return json.loads(cleaned_json)
                except json.JSONDecodeError:
                    pass
                
                # 正则表达式提取键值对
                pattern = r'"([^"]+)"\s*:\s*"?([^",\}\n]+)"?'
                matches = re.findall(pattern, response)
                if matches:
                    result = {}
                    for key, value in matches:
                        # 尝试将数字字符串转换为数字
                        value = value.strip()
                        try:
                            if value.isdigit():
                                value = int(value)
                            elif value.replace('.', '', 1).isdigit():
                                value = float(value)
                        except:
                            pass
                        result[key] = value
                    if result and "speaker_id" in result:  # 确保至少有speaker_id
                        return result
        
        # 如果是特定情况，尝试从文本中提取关键信息
        speaker_pattern = r'(?:下一个|下一位|接下来|应该是)([\u4e00-\u9fa5]{2,3})(?:说话|发言)'
        speaker_match = re.search(speaker_pattern, response)
        if speaker_match:
            # 检查是否能匹配到标准名字
            name_to_id = {
                "张伟": "001",
                "李娜": "002",
                "王强": "003",
                "陈思": "004",
                "赵阳": "005"
            }
            name = speaker_match.group(1)
            if name in name_to_id:
                return {
                    "speaker_id": name_to_id[name],
                    "speaker_name": name,
                    "reason": "从文本提取"
                }
        
        print(f"无法解析的响应: {response}")
        return {}
            
    except Exception as e:
        print(f"解析异常: {str(e)}")
        print(f"原始响应: {response}")
        return {} 