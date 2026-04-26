"""
Multi-AI Provider Support for SafetyIQ
Supports: Gemini, OpenAI, Anthropic, Azure OpenAI, Ollama, Rule-Based
Author: SafetyIQ Enterprise
License: MIT
"""

import os
import json
from abc import ABC, abstractmethod
from typing import Dict, Optional, Any
import requests


class AIProvider(ABC):
    """Abstract base class for AI providers."""
    
    def __init__(self, api_key: Optional[str] = None, config: Optional[Dict] = None):
        """Initialize provider with API key and config."""
        self.api_key = api_key
        self.config = config or {}
        self.name = self.__class__.__name__
        
    @abstractmethod
    def test_connection(self) -> bool:
        """Test if provider connection is valid. Return True if ok, False otherwise."""
        pass
    
    @abstractmethod
    def analyze(self, incident_text: str) -> Dict[str, Any]:
        """
        Analyze incident text and return AI insights.
        
        Args:
            incident_text: Masked incident description
            
        Returns:
            Dict with keys: {
                "provider": str,
                "insights": str,
                "confidence": float (0-1),
                "error": str (if failed)
            }
        """
        pass


class GeminiProvider(AIProvider):
    """Google Gemini AI Provider."""
    
    API_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent"
    
    def test_connection(self) -> bool:
        """Test Gemini API connection."""
        if not self.api_key:
            return False
        try:
            payload = {
                "contents": [{"parts": [{"text": "test"}]}]
            }
            response = requests.post(
                f"{self.API_URL}?key={self.api_key}",
                json=payload,
                timeout=5
            )
            return response.status_code == 200
        except Exception:
            return False
    
    def analyze(self, incident_text: str) -> Dict[str, Any]:
        """Analyze incident with Gemini."""
        if not self.api_key:
            return {
                "provider": "gemini",
                "insights": "",
                "confidence": 0.0,
                "error": "No API key configured"
            }
        
        try:
            prompt = f"""Review this safety incident (masked) and provide risk insights:

{incident_text}

Provide a brief analysis of:
1. Primary risk factors identified
2. Recommended immediate actions
3. Confidence level (0-100)

Be concise (2-3 sentences max)."""
            
            payload = {
                "contents": [{"parts": [{"text": prompt}]}]
            }
            
            response = requests.post(
                f"{self.API_URL}?key={self.api_key}",
                json=payload,
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                insights = result.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "")
                return {
                    "provider": "gemini",
                    "insights": insights,
                    "confidence": 0.85,
                    "error": None
                }
            else:
                return {
                    "provider": "gemini",
                    "insights": "",
                    "confidence": 0.0,
                    "error": f"API returned {response.status_code}"
                }
        except Exception as e:
            return {
                "provider": "gemini",
                "insights": "",
                "confidence": 0.0,
                "error": str(e)
            }


class OpenAIProvider(AIProvider):
    """OpenAI GPT-4 Provider."""
    
    API_URL = "https://api.openai.com/v1/chat/completions"
    
    def test_connection(self) -> bool:
        """Test OpenAI API connection."""
        if not self.api_key:
            return False
        try:
            headers = {"Authorization": f"Bearer {self.api_key}"}
            payload = {
                "model": "gpt-4o-mini",
                "messages": [{"role": "user", "content": "test"}],
                "max_tokens": 10
            }
            response = requests.post(
                self.API_URL,
                json=payload,
                headers=headers,
                timeout=5
            )
            return response.status_code == 200
        except Exception:
            return False
    
    def analyze(self, incident_text: str) -> Dict[str, Any]:
        """Analyze incident with OpenAI."""
        if not self.api_key:
            return {
                "provider": "openai",
                "insights": "",
                "confidence": 0.0,
                "error": "No API key configured"
            }
        
        try:
            headers = {"Authorization": f"Bearer {self.api_key}"}
            payload = {
                "model": "gpt-4o-mini",
                "messages": [{
                    "role": "user",
                    "content": f"""Review this safety incident (masked) and provide risk insights:

{incident_text}

Provide a brief analysis (2-3 sentences max) of primary risk factors and recommended actions."""
                }],
                "max_tokens": 300
            }
            
            response = requests.post(
                self.API_URL,
                json=payload,
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                insights = result.get("choices", [{}])[0].get("message", {}).get("content", "")
                return {
                    "provider": "openai",
                    "insights": insights,
                    "confidence": 0.88,
                    "error": None
                }
            else:
                return {
                    "provider": "openai",
                    "insights": "",
                    "confidence": 0.0,
                    "error": f"API returned {response.status_code}"
                }
        except Exception as e:
            return {
                "provider": "openai",
                "insights": "",
                "confidence": 0.0,
                "error": str(e)
            }


class AnthropicProvider(AIProvider):
    """Anthropic Claude Provider."""
    
    API_URL = "https://api.anthropic.com/v1/messages"
    
    def test_connection(self) -> bool:
        """Test Anthropic API connection."""
        if not self.api_key:
            return False
        try:
            headers = {"x-api-key": self.api_key}
            payload = {
                "model": "claude-opus-4-5",
                "max_tokens": 10,
                "messages": [{"role": "user", "content": "test"}]
            }
            response = requests.post(
                self.API_URL,
                json=payload,
                headers=headers,
                timeout=5
            )
            return response.status_code == 200
        except Exception:
            return False
    
    def analyze(self, incident_text: str) -> Dict[str, Any]:
        """Analyze incident with Claude."""
        if not self.api_key:
            return {
                "provider": "anthropic",
                "insights": "",
                "confidence": 0.0,
                "error": "No API key configured"
            }
        
        try:
            headers = {"x-api-key": self.api_key}
            payload = {
                "model": "claude-opus-4-5",
                "max_tokens": 300,
                "messages": [{
                    "role": "user",
                    "content": f"""Review this safety incident (masked) and provide risk insights:

{incident_text}

Provide a brief analysis (2-3 sentences max) of primary risk factors and recommended actions."""
                }]
            }
            
            response = requests.post(
                self.API_URL,
                json=payload,
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                insights = result.get("content", [{}])[0].get("text", "")
                return {
                    "provider": "anthropic",
                    "insights": insights,
                    "confidence": 0.90,
                    "error": None
                }
            else:
                return {
                    "provider": "anthropic",
                    "insights": "",
                    "confidence": 0.0,
                    "error": f"API returned {response.status_code}"
                }
        except Exception as e:
            return {
                "provider": "anthropic",
                "insights": "",
                "confidence": 0.0,
                "error": str(e)
            }


class AzureOpenAIProvider(AIProvider):
    """Azure OpenAI Provider (Enterprise)."""
    
    def __init__(self, api_key: Optional[str] = None, config: Optional[Dict] = None):
        """Initialize Azure provider with endpoint and deployment."""
        super().__init__(api_key, config)
        self.endpoint = config.get("endpoint") if config else None
        self.deployment = config.get("deployment", "gpt-4") if config else "gpt-4"
    
    def test_connection(self) -> bool:
        """Test Azure OpenAI connection."""
        if not self.api_key or not self.endpoint:
            return False
        try:
            headers = {"api-key": self.api_key}
            url = f"{self.endpoint}/openai/deployments/{self.deployment}/chat/completions?api-version=2024-02-15-preview"
            payload = {
                "messages": [{"role": "user", "content": "test"}],
                "max_tokens": 10
            }
            response = requests.post(
                url,
                json=payload,
                headers=headers,
                timeout=5
            )
            return response.status_code == 200
        except Exception:
            return False
    
    def analyze(self, incident_text: str) -> Dict[str, Any]:
        """Analyze incident with Azure OpenAI."""
        if not self.api_key or not self.endpoint:
            return {
                "provider": "azure",
                "insights": "",
                "confidence": 0.0,
                "error": "No API key or endpoint configured"
            }
        
        try:
            headers = {"api-key": self.api_key}
            url = f"{self.endpoint}/openai/deployments/{self.deployment}/chat/completions?api-version=2024-02-15-preview"
            
            payload = {
                "messages": [{
                    "role": "user",
                    "content": f"""Review this safety incident (masked) and provide risk insights:

{incident_text}

Provide a brief analysis (2-3 sentences max) of primary risk factors and recommended actions."""
                }],
                "max_tokens": 300
            }
            
            response = requests.post(
                url,
                json=payload,
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                insights = result.get("choices", [{}])[0].get("message", {}).get("content", "")
                return {
                    "provider": "azure",
                    "insights": insights,
                    "confidence": 0.88,
                    "error": None
                }
            else:
                return {
                    "provider": "azure",
                    "insights": "",
                    "confidence": 0.0,
                    "error": f"API returned {response.status_code}"
                }
        except Exception as e:
            return {
                "provider": "azure",
                "insights": "",
                "confidence": 0.0,
                "error": str(e)
            }


class OllamaProvider(AIProvider):
    """Ollama Local AI Provider (Air-Gapped)."""
    
    def __init__(self, api_key: Optional[str] = None, config: Optional[Dict] = None):
        """Initialize Ollama provider."""
        super().__init__(api_key, config)
        self.base_url = (config.get("base_url") if config else None) or "http://localhost:11434"
        self.model = (config.get("model") if config else None) or "mistral"
    
    def test_connection(self) -> bool:
        """Test Ollama connection."""
        try:
            response = requests.get(
                f"{self.base_url}/api/tags",
                timeout=5
            )
            return response.status_code == 200
        except Exception:
            return False
    
    def analyze(self, incident_text: str) -> Dict[str, Any]:
        """Analyze incident with Ollama (local)."""
        try:
            prompt = f"""Review this safety incident (masked) and provide risk insights:

{incident_text}

Provide a brief analysis (2-3 sentences max) of primary risk factors and recommended actions."""
            
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False
            }
            
            response = requests.post(
                f"{self.base_url}/api/generate",
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                insights = result.get("response", "")
                return {
                    "provider": "ollama",
                    "insights": insights,
                    "confidence": 0.75,
                    "error": None
                }
            else:
                return {
                    "provider": "ollama",
                    "insights": "",
                    "confidence": 0.0,
                    "error": f"API returned {response.status_code}"
                }
        except Exception as e:
            return {
                "provider": "ollama",
                "insights": "",
                "confidence": 0.0,
                "error": str(e)
            }


class RuleBasedProvider(AIProvider):
    """Pure Rule-Based Provider (No LLM, No Internet)."""
    
    def test_connection(self) -> bool:
        """Rule-based provider always works (offline)."""
        return True
    
    def analyze(self, incident_text: str) -> Dict[str, Any]:
        """Analyze incident using rules only."""
        insights = self._rule_based_analysis(incident_text)
        return {
            "provider": "rule-based",
            "insights": insights,
            "confidence": 0.70,
            "error": None
        }
    
    def _rule_based_analysis(self, incident_text: str) -> str:
        """Simple rule-based analysis."""
        insights = []
        text_lower = incident_text.lower()
        
        if "critical" in text_lower or "major" in text_lower:
            insights.append("• CRITICAL severity detected: Immediate escalation required")
        
        if "equipment" in text_lower or "machinery" in text_lower:
            insights.append("• Equipment-related risk: Verify maintenance status")
        
        if "worker" in text_lower or "employee" in text_lower:
            insights.append("• Personnel involved: Assess training compliance and fatigue levels")
        
        if "heat" in text_lower or "temperature" in text_lower or "cold" in text_lower:
            insights.append("• Environmental hazard: Enhance monitoring and controls")
        
        if "maintenance" in text_lower or "overdue" in text_lower:
            insights.append("• Maintenance backlog detected: Prioritize remediation")
        
        if not insights:
            insights.append("• Standard risk assessment: Monitor incident patterns")
        
        return "\n".join(insights)


class AIProviderManager:
    """Manages multiple AI providers with graceful fallback."""
    
    SUPPORTED_PROVIDERS = {
        "gemini": GeminiProvider,
        "openai": OpenAIProvider,
        "anthropic": AnthropicProvider,
        "azure": AzureOpenAIProvider,
        "ollama": OllamaProvider,
        "none": RuleBasedProvider
    }
    
    def __init__(self, provider_name: str = "none", api_key: Optional[str] = None, 
                 config: Optional[Dict] = None, fallback_chain: Optional[list] = None):
        """
        Initialize provider manager.
        
        Args:
            provider_name: Primary provider ('gemini', 'openai', 'anthropic', 'azure', 'ollama', 'none')
            api_key: API key for the provider
            config: Additional config (endpoint for Azure, base_url for Ollama)
            fallback_chain: List of providers to try if primary fails
        """
        self.primary_provider = provider_name
        self.api_key = api_key
        self.config = config or {}
        
        # Default fallback chain if primary fails
        self.fallback_chain = fallback_chain or [
            "ollama",    # Try local first
            "none"       # Always fallback to rule-based
        ]
        
        # Initialize primary provider
        self.provider = self._create_provider(provider_name, api_key, config)
    
    def _create_provider(self, provider_name: str, api_key: Optional[str], 
                        config: Optional[Dict]) -> AIProvider:
        """Create a provider instance."""
        if provider_name not in self.SUPPORTED_PROVIDERS:
            provider_name = "none"
        
        provider_class = self.SUPPORTED_PROVIDERS[provider_name]
        return provider_class(api_key=api_key, config=config)
    
    def test_connection(self) -> bool:
        """Test current provider connection."""
        return self.provider.test_connection()
    
    def analyze(self, incident_text: str, retry_fallback: bool = True) -> Dict[str, Any]:
        """
        Analyze incident with automatic fallback on failure.
        
        Args:
            incident_text: Masked incident description
            retry_fallback: If True, try fallback providers on failure
            
        Returns:
            Analysis result from provider that succeeds
        """
        result = self.provider.analyze(incident_text)
        
        # If no error, return immediately
        if not result.get("error") and result.get("insights"):
            return result
        
        # Fallback to other providers if enabled
        if retry_fallback and self.fallback_chain:
            for fallback_name in self.fallback_chain:
                if fallback_name == self.primary_provider:
                    continue
                
                fallback_provider = self._create_provider(
                    fallback_name, 
                    self.api_key, 
                    self.config
                )
                fallback_result = fallback_provider.analyze(incident_text)
                
                if not fallback_result.get("error") and fallback_result.get("insights"):
                    return fallback_result
        
        # Return original result if all else fails
        return result
    
    def get_provider_info(self) -> Dict[str, Any]:
        """Get info about current provider."""
        return {
            "primary": self.primary_provider,
            "provider_name": self.provider.name,
            "connected": self.test_connection(),
            "fallback_chain": self.fallback_chain
        }


def create_provider_from_config(config: Dict[str, Any]) -> AIProviderManager:
    """Create provider manager from config dict."""
    provider_name = config.get("ai_provider", "none")
    api_key = os.getenv(config.get("api_key_env", ""), None)
    
    provider_config = {}
    if provider_name == "azure":
        provider_config = {
            "endpoint": config.get("azure_endpoint"),
            "deployment": config.get("azure_deployment", "gpt-4")
        }
    elif provider_name == "ollama":
        provider_config = {
            "base_url": config.get("ollama_base_url", "http://localhost:11434"),
            "model": config.get("ollama_model", "mistral")
        }
    
    fallback_chain = config.get("fallback_chain", ["ollama", "none"])
    
    return AIProviderManager(
        provider_name=provider_name,
        api_key=api_key,
        config=provider_config,
        fallback_chain=fallback_chain
    )
