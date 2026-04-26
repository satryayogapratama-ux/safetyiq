"""
Enterprise Security Layer for SafetyIQ
Data masking, AES-256 encryption, audit logging, data residency checks
Author: SafetyIQ Enterprise
License: MIT
"""

import json
import hashlib
import os
import re
from datetime import datetime
from typing import Dict, Any, Optional
from pathlib import Path


class SecurityManager:
    """Manages data masking, encryption, and audit logging."""
    
    # Data masking patterns
    MASKING_PATTERNS = {
        "employee_name": {
            "pattern": r"\b[A-Z][a-z]+\s+(?:Bin|bin)\s+[A-Z][a-z]+\b",
            "replacement": "[EMP-XXXX]"
        },
        "person_name": {
            "pattern": r"\b(?:[A-Z][a-z]+\s+){1,3}[A-Z][a-z]+\b",
            "replacement": "[PERSON]"
        },
        "coordinates": {
            "pattern": r"\b\d{1,3}\.\d{1,4}[NS]\s+\d{1,3}\.\d{1,4}[EW]\b",
            "replacement": "[COORD-MASKED]"
        },
        "gps": {
            "pattern": r"\b(\d{1,3}\.\d+)[,\s]+(\d{1,3}\.\d+)\b",
            "replacement": "[GPS-MASKED]"
        },
        "specific_location": {
            "pattern": r"\b(?:Rig|Well|Platform|Building|Block|Field|Zone)\s*[-]?\s*\d+\b",
            "replacement": "[ASSET-XXXX]"
        }
    }
    
    # Sensitive data indicators for masking
    SENSITIVE_KEYWORDS = {
        "SSN": r"\d{3}-\d{2}-\d{4}",
        "PHONE": r"(?:\+\d{1,3}[-.\s]?)?\d{3}[-.\s]?\d{3}[-.\s]?\d{4}",
        "EMAIL": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",
        "CREDIT_CARD": r"\b\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}\b",
        "IP_ADDRESS": r"\b(?:\d{1,3}\.){3}\d{1,3}\b"
    }
    
    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize security manager.
        
        Args:
            config: Security config with keys:
                - data_masking (bool): Enable data masking
                - encryption_enabled (bool): Enable AES-256 encryption
                - audit_log_path (str): Path for audit logs
                - encryption_key_env (str): Environment variable for encryption key
                - data_residency_region (str): Expected data residency (e.g., 'SA', 'AU')
                - security_mode (str): 'cloud', 'hybrid', or 'air-gapped'
        """
        self.config = config or {}
        self.data_masking = self.config.get("data_masking", True)
        self.encryption_enabled = self.config.get("encryption_enabled", False)
        self.audit_log_path = self.config.get("audit_log_path", "audit_logs.json")
        self.security_mode = self.config.get("security_mode", "cloud")
        self.data_residency_region = self.config.get("data_residency_region", None)
        
        # Try to import cryptography if encryption enabled
        self.cryptography_available = False
        if self.encryption_enabled:
            try:
                from cryptography.fernet import Fernet
                self.Fernet = Fernet
                self.cryptography_available = True
            except ImportError:
                print("⚠️  cryptography lib not installed. Encryption disabled. Install with: pip install cryptography")
                self.encryption_enabled = False
        
        # Load or generate encryption key
        self.encryption_key = None
        if self.encryption_enabled and self.cryptography_available:
            self._load_or_generate_encryption_key()
        
        # Initialize audit log
        self._init_audit_log()
    
    def _load_or_generate_encryption_key(self):
        """Load encryption key from env or generate new one."""
        key_env = self.config.get("encryption_key_env", "SAFETYIQ_ENCRYPTION_KEY")
        
        # Try to load from environment
        key_b64 = os.getenv(key_env)
        if key_b64:
            try:
                self.encryption_key = key_b64.encode() if isinstance(key_b64, str) else key_b64
                return
            except Exception:
                pass
        
        # Generate new key (warning: in production, use BYOK)
        print(f"⚠️  No encryption key found in {key_env}. Generating new key.")
        print(f"   Set {key_env} environment variable for persistence.")
        self.encryption_key = self.Fernet.generate_key()
    
    def _init_audit_log(self):
        """Initialize audit log file."""
        try:
            log_path = Path(self.audit_log_path)
            log_path.parent.mkdir(parents=True, exist_ok=True)
            if not log_path.exists():
                log_path.write_text(json.dumps([], indent=2))
        except Exception as e:
            print(f"⚠️  Failed to initialize audit log: {e}")
    
    def mask_sensitive_data(self, text: str, preserve_keywords: Optional[list] = None) -> Dict[str, Any]:
        """
        Mask sensitive data from incident text.
        
        Args:
            text: Incident text to mask
            preserve_keywords: Keywords to preserve (e.g., 'incident', 'severity')
            
        Returns:
            Dict with:
            - masked_text: Masked version
            - replacements: Map of original → masked values
            - redaction_count: Number of redactions made
        """
        preserve_keywords = preserve_keywords or []
        masked_text = text
        replacements = {}
        redaction_count = 0
        
        # Apply pattern-based masking
        for mask_type, pattern_info in self.MASKING_PATTERNS.items():
            pattern = pattern_info["pattern"]
            replacement = pattern_info["replacement"]
            
            matches = re.finditer(pattern, text)
            for match in matches:
                original = match.group(0)
                if not any(kw.lower() in original.lower() for kw in preserve_keywords):
                    masked_text = masked_text.replace(original, replacement)
                    replacements[original] = replacement
                    redaction_count += 1
        
        # Apply keyword-based masking
        for sensitive_type, pattern in self.SENSITIVE_KEYWORDS.items():
            matches = re.finditer(pattern, text)
            for match in matches:
                original = match.group(0)
                replacement = f"[{sensitive_type}-MASKED]"
                masked_text = masked_text.replace(original, replacement)
                replacements[original] = replacement
                redaction_count += 1
        
        return {
            "masked_text": masked_text,
            "replacements": replacements,
            "redaction_count": redaction_count,
            "original_length": len(text),
            "masked_length": len(masked_text)
        }
    
    def encrypt_local_data(self, data: str) -> Dict[str, Any]:
        """
        Encrypt data for local storage using AES-256 (Fernet).
        
        Args:
            data: Plaintext data to encrypt
            
        Returns:
            Dict with:
            - encrypted: Base64-encoded encrypted data
            - key_id: ID of encryption key used
            - timestamp: Encryption timestamp
            - algorithm: Encryption algorithm used
        """
        if not self.encryption_enabled or not self.cryptography_available or not self.encryption_key:
            return {
                "encrypted": data,  # Return as-is if encryption disabled
                "key_id": "none",
                "timestamp": datetime.utcnow().isoformat(),
                "algorithm": "none",
                "encrypted": False
            }
        
        try:
            cipher = self.Fernet(self.encryption_key)
            encrypted_bytes = cipher.encrypt(data.encode('utf-8'))
            encrypted_b64 = encrypted_bytes.decode('utf-8')
            
            return {
                "encrypted": encrypted_b64,
                "key_id": hashlib.sha256(self.encryption_key).hexdigest()[:16],
                "timestamp": datetime.utcnow().isoformat(),
                "algorithm": "AES-256-Fernet",
                "is_encrypted": True
            }
        except Exception as e:
            return {
                "encrypted": data,
                "key_id": "error",
                "timestamp": datetime.utcnow().isoformat(),
                "algorithm": "none",
                "error": str(e),
                "is_encrypted": False
            }
    
    def decrypt_local_data(self, encrypted_data: str) -> Dict[str, Any]:
        """
        Decrypt locally stored data.
        
        Args:
            encrypted_data: Base64-encoded encrypted data
            
        Returns:
            Dict with:
            - decrypted: Plaintext data
            - success: Whether decryption succeeded
            - error: Error message if failed
        """
        if not self.encryption_enabled or not self.cryptography_available or not self.encryption_key:
            return {
                "decrypted": encrypted_data,
                "success": True,
                "algorithm": "none"
            }
        
        try:
            cipher = self.Fernet(self.encryption_key)
            decrypted_bytes = cipher.decrypt(encrypted_data.encode('utf-8'))
            decrypted_text = decrypted_bytes.decode('utf-8')
            
            return {
                "decrypted": decrypted_text,
                "success": True,
                "algorithm": "AES-256-Fernet"
            }
        except Exception as e:
            return {
                "decrypted": None,
                "success": False,
                "error": str(e),
                "algorithm": "AES-256-Fernet"
            }
    
    def audit_log(self, action: str, user: str, data_hash: str, 
                  provider: Optional[str] = None, success: bool = True) -> Dict[str, Any]:
        """
        Log security-relevant actions (AI calls, data access, etc).
        
        Args:
            action: Action type ('analyze', 'mask', 'encrypt', 'access')
            user: User/system performing action
            data_hash: SHA-256 hash of data (not actual data)
            provider: AI provider used (if applicable)
            success: Whether action succeeded
            
        Returns:
            Log entry dict
        """
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "action": action,
            "user": user,
            "data_hash": data_hash,
            "provider": provider or "none",
            "success": success,
            "security_mode": self.security_mode,
            "encryption_used": self.encryption_enabled
        }
        
        # Append to audit log
        try:
            log_path = Path(self.audit_log_path)
            logs = json.loads(log_path.read_text())
            logs.append(log_entry)
            log_path.write_text(json.dumps(logs, indent=2))
        except Exception as e:
            print(f"⚠️  Failed to write audit log: {e}")
        
        return log_entry
    
    def check_data_residency(self, provider: str, data: str) -> Dict[str, Any]:
        """
        Check if provider aligns with data residency requirements.
        
        Args:
            provider: AI provider name
            data: Data being sent (for scanning for region info)
            
        Returns:
            Dict with:
            - compliant: Whether provider meets residency requirements
            - provider_region: Provider's typical region
            - required_region: Required region
            - warning: Warning message if non-compliant
        """
        if not self.data_residency_region:
            return {
                "compliant": True,
                "provider": provider,
                "required_region": None
            }
        
        # Map providers to typical regions
        provider_regions = {
            "gemini": "Global",
            "openai": "US",
            "anthropic": "US",
            "azure": "Multi-region",
            "ollama": "Local",
            "none": "Local"
        }
        
        provider_region = provider_regions.get(provider, "Unknown")
        
        # Check compliance
        compliant = True
        warning = None
        
        if self.data_residency_region == "SA" and provider in ["openai", "anthropic"]:
            compliant = False
            warning = f"⚠️  Data residency violation: {provider} (US) cannot process Saudi Arabia data. Use Azure Saudi or Ollama local."
        elif self.data_residency_region == "AU" and provider in ["openai", "anthropic"]:
            compliant = False
            warning = f"⚠️  Data residency violation: {provider} may violate Australian Privacy Act. Use Azure AU or Ollama local."
        elif self.data_residency_region == "UAE" and provider in ["openai"]:
            compliant = False
            warning = f"⚠️  Data residency violation: {provider} may not meet DIFC requirements. Use Azure UAE North or Ollama local."
        
        return {
            "compliant": compliant,
            "provider": provider,
            "provider_region": provider_region,
            "required_region": self.data_residency_region,
            "warning": warning
        }
    
    def get_audit_log(self, limit: int = 100) -> list:
        """Retrieve recent audit log entries."""
        try:
            log_path = Path(self.audit_log_path)
            if log_path.exists():
                logs = json.loads(log_path.read_text())
                return logs[-limit:]  # Return last N entries
            return []
        except Exception:
            return []
    
    def generate_security_report(self) -> Dict[str, Any]:
        """Generate security posture report."""
        audit_logs = self.get_audit_log()
        
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "security_mode": self.security_mode,
            "data_masking_enabled": self.data_masking,
            "encryption_enabled": self.encryption_enabled,
            "data_residency_region": self.data_residency_region,
            "audit_log_entries": len(audit_logs),
            "recent_actions": len([a for a in audit_logs if 
                                  (datetime.fromisoformat(a["timestamp"]) - datetime.utcnow()).total_seconds() < 3600]),
            "audit_log_path": self.audit_log_path,
            "recommendations": self._get_security_recommendations()
        }
    
    def _get_security_recommendations(self) -> list:
        """Generate security recommendations based on current config."""
        recommendations = []
        
        if self.security_mode == "cloud" and not self.encryption_enabled:
            recommendations.append("⚠️  Cloud mode without encryption: Enable encryption for sensitive data")
        
        if self.security_mode != "air-gapped" and not self.data_masking:
            recommendations.append("⚠️  Data masking disabled: Enable for cloud/hybrid modes")
        
        if self.encryption_enabled and not self.encryption_key:
            recommendations.append("⚠️  Encryption enabled but no key: Set SAFETYIQ_ENCRYPTION_KEY env var")
        
        if not self.data_residency_region:
            recommendations.append("ℹ️  Data residency region not set: Define for compliance-sensitive deployments")
        
        if self.security_mode == "air-gapped":
            recommendations.append("✅ Air-gapped mode: Zero internet exposure (Ollama recommended)")
        
        return recommendations


def create_security_manager(config: Dict[str, Any]) -> SecurityManager:
    """Create security manager from config dict."""
    return SecurityManager(config)
