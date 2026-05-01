"""
LLM模型模块 - 统一模型接口，支持多模型
"""
import os
import json
import requests
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class Message:
    role: str
    content: str
    tool_calls: Optional[List[Dict]] = None
    tool_call_id: Optional[str] = None


@dataclass
class ModelResponse:
    content: Optional[str] = None
    tool_calls: Optional[List[Dict]] = None
    usage: Optional[Dict[str, int]] = None
    model: Optional[str] = None

class BaseModel(ABC):
    def __init__(self, model_id: str, api_key: Optional[str] = None, base_url: Optional[str] = None):
        self.model_id = model_id
        self.api_key = api_key or os.getenv(self._api_key_env())
        self.base_url = base_url or self._default_base_url()

    @abstractmethod
    def _api_key_env(self) -> str: pass

    @abstractmethod
    def _default_base_url(self) -> str: pass

    @abstractmethod
    def invoke(self, messages: List[Message], tools: Optional[List[Dict]] = None, **kwargs) -> ModelResponse: pass

    def _build_messages(self, messages: List[Message]) -> List[Dict]:
        result = []
        for msg in messages:
            data = {"role": msg.role, "content": msg.content}
            if msg.tool_calls: data["tool_calls"] = msg.tool_calls
            if msg.tool_call_id: data["tool_call_id"] = msg.tool_call_id
            result.append(data)
        return result

    def _parse_tool_calls(self, data: Dict) -> Optional[List[Dict]]:
        choices = data.get("choices", [])
        if not choices: return None
        return choices[0].get("message", {}).get("tool_calls")

    def _parse_content(self, data: Dict) -> Optional[str]:
        choices = data.get("choices", [])
        if not choices: return None
        return choices[0].get("message", {}).get("content")

class MiniMaxModel(BaseModel):
    def _api_key_env(self) -> str: return "MINIMAX_API_KEY"
    def _default_base_url(self) -> str: return "https://api.minimaxi.com/v1"

    def _convert_tools_for_minimax(self, tools: List[Dict]) -> List[Dict]:
        return [{"type": "function", "function": {
            "name": t.get("name", ""),
            "description": t.get("description", ""),
            "parameters": t.get("parameters", {})
        }} for t in tools]

    def invoke(self, messages: List[Message], tools: Optional[List[Dict]] = None, **kwargs) -> ModelResponse:
        import time
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        payload = {"model": self.model_id, "messages": self._build_messages(messages)}
        if tools: payload["tools"] = self._convert_tools_for_minimax(tools)

        timeout = kwargs.get("timeout", 180)
        max_retries = 3
        base_delay = 10

        for attempt in range(max_retries):
            try:
                resp = requests.post(f"{self.base_url}/chat/completions", headers=headers, json=payload, timeout=timeout)
                resp.raise_for_status()
                data = resp.json()
                return ModelResponse(content=self._parse_content(data), tool_calls=self._parse_tool_calls(data), usage=data.get("usage"), model=self.model_id)
            except (requests.exceptions.ReadTimeout, requests.exceptions.ConnectionError, requests.exceptions.HTTPError) as e:
                if attempt < max_retries - 1:
                    delay = base_delay * (2 ** attempt)
                    print(f"   ⚠️ API调用失败 (尝试 {attempt + 1}/{max_retries}): {str(e)[:50]}... 等待 {delay} 秒后重试")
                    time.sleep(delay)
                else:
                    print(f"   ❌ API调用最终失败: {str(e)[:100]}")
                    raise

def get_model_from_config(model_name: str) -> BaseModel:
    config_path = os.path.join(os.path.dirname(__file__), "config.json")
    with open(config_path, "r") as f:
        config = json.load(f)
    if model_name == "minimax":
        model_config = config.get("minimax", {})
        return MiniMaxModel(
            model_id=model_config.get("model_id", "MiniMax-M2.7"),
            api_key=model_config.get("api_key"),
            base_url=model_config.get("base_url")
        )
    raise ValueError(f"Unsupported model: {model_name}")
