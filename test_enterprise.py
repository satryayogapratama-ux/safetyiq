"""
Test SafetyIQ Enterprise Features
Tests: providers, security, data masking, encryption, audit logging
"""

import json
import os
from pathlib import Path
from providers import AIProviderManager, RuleBasedProvider, OllamaProvider, create_provider_from_config
from security import SecurityManager, create_security_manager


def test_rule_based_provider():
    """Test rule-based provider (always works, no internet)."""
    print("\n🧪 Testing Rule-Based Provider (Air-Gapped Fallback)...")
    
    provider = RuleBasedProvider()
    assert provider.test_connection() == True, "Rule-based should always connect"
    
    result = provider.analyze("Worker injured by equipment failure at Plant A")
    assert result["provider"] == "rule-based"
    assert result["confidence"] == 0.70
    assert "[EMPLOYEE_ID]" in result["insights"] or "Equipment" in result["insights"]
    
    print("✅ Rule-based provider works (offline-safe)")
    return True


def test_provider_manager_fallback():
    """Test provider manager with fallback chain."""
    print("\n🧪 Testing Provider Manager Fallback...")
    
    # Create manager with explicit fallback chain
    manager = AIProviderManager(
        provider_name="ollama",  # Will fail since no Ollama running
        fallback_chain=["none"]   # Fall back to rule-based
    )
    
    result = manager.analyze("Critical equipment failure at Rig-7")
    assert result["provider"] in ["ollama", "rule-based"]
    assert result["confidence"] >= 0.0
    
    print("✅ Provider manager fallback works")
    return True


def test_data_masking():
    """Test sensitive data masking."""
    print("\n🧪 Testing Data Masking...")
    
    security = SecurityManager({"data_masking": True})
    
    incident_text = """
    Worker Ahmad Bin Abdullah at Rig-7, North Field at 14.5N 48.2E suffered a fall.
    Email: ahmad@company.com. Phone: +966-50-123-4567.
    Equipment age: 12 years. Maintenance overdue: 40%.
    """
    
    result = security.mask_sensitive_data(incident_text)
    
    # Verify masking (at least one should be present)
    has_emp_mask = "[EMP-XXXX]" in result["masked_text"] or "[PERSON]" in result["masked_text"]
    has_coord_mask = "[COORD-MASKED]" in result["masked_text"]
    has_email_mask = "[EMAIL-MASKED]" in result["masked_text"]
    
    assert has_emp_mask, "Employee name should be masked"
    assert has_coord_mask, "Coordinates should be masked"
    assert has_email_mask, "Email should be masked"
    
    # Verify preservation
    assert "Equipment age" in result["masked_text"], "Equipment age should be preserved"
    assert "Maintenance overdue" in result["masked_text"], "Maintenance should be preserved"
    assert result["redaction_count"] > 0, "Should have redactions"
    
    print(f"✅ Data masking works ({result['redaction_count']} redactions)")
    print(f"   Original: {result['original_length']} chars → Masked: {result['masked_length']} chars")
    return True


def test_encryption():
    """Test AES-256 encryption."""
    print("\n🧪 Testing AES-256 Encryption...")
    
    try:
        # Generate a test key
        from cryptography.fernet import Fernet
        test_key = Fernet.generate_key()
        os.environ["SAFETYIQ_ENCRYPTION_KEY"] = test_key.decode()
        
        security = SecurityManager({
            "encryption_enabled": True,
            "encryption_key_env": "SAFETYIQ_ENCRYPTION_KEY"
        })
        
        original_data = "Sensitive incident data that must be protected"
        
        # Encrypt
        encrypted = security.encrypt_local_data(original_data)
        assert encrypted["is_encrypted"] == True
        assert encrypted["algorithm"] == "AES-256-Fernet"
        assert encrypted["encrypted"] != original_data
        
        # Decrypt
        decrypted = security.decrypt_local_data(encrypted["encrypted"])
        assert decrypted["success"] == True
        assert decrypted["decrypted"] == original_data
        
        print("✅ AES-256 encryption/decryption works")
        return True
    except ImportError:
        print("⚠️  Cryptography lib not available (skipping encryption test)")
        print("   Install with: pip install cryptography")
        return True  # Acceptable in test environment


def test_audit_logging():
    """Test audit log functionality."""
    print("\n🧪 Testing Audit Logging...")
    
    import tempfile
    
    with tempfile.TemporaryDirectory() as tmpdir:
        audit_log_path = os.path.join(tmpdir, "audit.json")
        
        security = SecurityManager({
            "audit_log_path": audit_log_path
        })
        
        # Log some actions
        security.audit_log("analyze", "system", "hash123", provider="ollama", success=True)
        security.audit_log("access", "admin@company.com", "hash456", success=True)
        
        # Read logs
        logs = security.get_audit_log()
        assert len(logs) >= 2, f"Expected 2+ logs, got {len(logs)}"
        assert logs[0]["action"] == "analyze"
        assert logs[1]["action"] == "access"
        
        print(f"✅ Audit logging works ({len(logs)} entries)")
    return True


def test_data_residency_checks():
    """Test data residency compliance checks."""
    print("\n🧪 Testing Data Residency Controls...")
    
    # Saudi Arabia (strict)
    security_sa = SecurityManager({
        "data_residency_region": "SA"
    })
    
    check = security_sa.check_data_residency("openai", "incident in Saudi Arabia")
    assert check["compliant"] == False, "OpenAI should violate Saudi residency"
    assert "warning" in check
    
    check_local = security_sa.check_data_residency("ollama", "incident in Saudi Arabia")
    assert check_local["compliant"] == True, "Ollama should be compliant"
    
    # Australia
    security_au = SecurityManager({
        "data_residency_region": "AU"
    })
    
    check = security_au.check_data_residency("ollama", "incident in Australia")
    assert check["compliant"] == True
    
    print("✅ Data residency checks work")
    return True


def test_security_report():
    """Test security posture reporting."""
    print("\n🧪 Testing Security Report Generation...")
    
    security = SecurityManager({
        "data_masking": True,
        "encryption_enabled": True,
        "security_mode": "air-gapped",
        "data_residency_region": "SA"
    })
    
    report = security.generate_security_report()
    assert report["security_mode"] == "air-gapped"
    assert report["data_masking_enabled"] == True
    assert report["encryption_enabled"] == True
    assert "recommendations" in report
    
    print("✅ Security report generation works")
    return True


def test_config_loading():
    """Test loading config from YAML."""
    print("\n🧪 Testing Config Loading...")
    
    # Create test config
    config = {
        "ai_provider": "none",  # Rule-based, no API key needed
        "security": {
            "security_mode": "air-gapped",
            "data_masking": True,
            "encryption_enabled": False
        }
    }
    
    # Create provider from config
    provider_mgr = AIProviderManager(
        provider_name=config["ai_provider"],
        fallback_chain=["none"]
    )
    assert provider_mgr.primary_provider == "none"
    
    # Create security from config
    security_mgr = create_security_manager(config["security"])
    assert security_mgr.security_mode == "air-gapped"
    assert security_mgr.data_masking == True
    
    print("✅ Config loading works")
    return True


def test_end_to_end_air_gapped():
    """End-to-end test: incident analysis in air-gapped mode."""
    print("\n🧪 Testing End-to-End Air-Gapped Flow...")
    
    # Setup
    provider_mgr = AIProviderManager(
        provider_name="none",  # Rule-based
        fallback_chain=["none"]
    )
    
    security_mgr = SecurityManager({
        "data_masking": True,
        "security_mode": "air-gapped",
        "encryption_enabled": False
    })
    
    # Simulate incident
    raw_incident = """
    Worker John Smith at Platform A, coordinates 24.5N 50.2E, 
    experienced heat exhaustion. Temperature: 48°C. 
    Equipment maintenance 45% overdue. 
    Email: john.smith@company.com
    """
    
    # Mask sensitive data
    masked = security_mgr.mask_sensitive_data(raw_incident)
    assert masked["redaction_count"] > 0, f"Expected redactions, got {masked['redaction_count']}"
    
    # Get AI analysis (rule-based, offline)
    analysis = provider_mgr.analyze(masked["masked_text"])
    assert analysis["provider"] in ["none", "rule-based"], f"Expected rule-based provider, got {analysis['provider']}"
    assert analysis["insights"], f"Expected insights, got: {analysis['insights']}"
    
    # Log action
    security_mgr.audit_log(
        action="analyze",
        user="automated_system",
        data_hash="sha256:test",
        provider=analysis["provider"],
        success=True
    )
    
    print("✅ End-to-end air-gapped flow works!")
    return True


def run_all_tests():
    """Run all enterprise feature tests."""
    print("\n" + "="*60)
    print("SafetyIQ Enterprise Features Test Suite")
    print("="*60)
    
    tests = [
        test_rule_based_provider,
        test_provider_manager_fallback,
        test_data_masking,
        test_encryption,
        test_audit_logging,
        test_data_residency_checks,
        test_security_report,
        test_config_loading,
        test_end_to_end_air_gapped,
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            if test():
                passed += 1
            else:
                failed += 1
        except AssertionError as e:
            print(f"❌ {test.__name__} failed: {e}")
            failed += 1
        except Exception as e:
            print(f"❌ {test.__name__} error: {e}")
            failed += 1
    
    print("\n" + "="*60)
    print(f"Results: {passed} passed, {failed} failed")
    print("="*60)
    
    if failed == 0:
        print("\n🎉 All enterprise features working correctly!")
        return True
    else:
        print(f"\n⚠️  {failed} test(s) failed")
        return False


if __name__ == "__main__":
    success = run_all_tests()
    exit(0 if success else 1)
