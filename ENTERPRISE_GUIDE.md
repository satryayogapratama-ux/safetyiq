# SafetyIQ Enterprise Deployment Guide

_For Corporate IT Teams, Security Officers, and Compliance Managers_

---

## Table of Contents

1. [Security Modes](#security-modes)
2. [Regional Compliance](#regional-compliance)
3. [Deployment Architectures](#deployment-architectures)
4. [Installation & Setup](#installation--setup)
5. [Data Residency Controls](#data-residency-controls)
6. [BYOK (Bring Your Own Key)](#byok-bring-your-own-key)
7. [Audit & Compliance](#audit--compliance)
8. [Troubleshooting](#troubleshooting)

---

## Security Modes

SafetyIQ supports three security modes to match your data governance requirements:

### 1. 🟢 AIR-GAPPED MODE (Most Secure)
- **Zero Internet:** All processing happens locally
- **AI Engine:** Ollama (self-hosted, open-source)
- **Data Residency:** 100% on-premise
- **Use Case:** Government agencies, military contractors, Fortune 500 with strict data policies
- **Example Customers:** Saudi Aramco, ADNOC, Rosneft (Intranet-only)

**Setup:**
```bash
# Install Ollama (self-hosted LLM)
curl https://ollama.ai/install.sh | sh

# Download model (offline)
ollama pull mistral

# Run SafetyIQ
python safetyiq.py --mode air-gapped
```

**Config:**
```yaml
ai_provider: "ollama"
security:
  security_mode: "air-gapped"
  data_residency_region: "SA"  # or your country code
```

---

### 2. 🟡 HYBRID MODE (Balanced)
- **Local ML:** On-premise machine learning for risk scoring
- **LLM Summary:** Cloud AI analyzes only masked, summarized data
- **Data Residency:** Sensitive data stays local; only non-sensitive summary goes to cloud
- **Use Case:** Large corporations wanting cloud benefits without full data exposure
- **Example Customers:** Australian mining companies, SE Asian manufacturers

**Setup:**
```yaml
ai_provider: "azure"  # or "openai", "gemini"
security:
  security_mode: "hybrid"
  data_masking: true
  encryption_enabled: true
  data_residency_region: "AU"
```

**Flow:**
```
Raw Incident Report
    ↓
[Local SafetyIQ ML]  → Risk Score (0-100)
    ↓
[Data Masking]      → Remove names, locations, coordinates
    ↓
[Encryption]        → AES-256 encrypt masked data
    ↓
[Cloud LLM]         → Analyze encrypted summary only
    ↓
[Audit Log]         → Log all actions locally
```

---

### 3. 🔴 CLOUD MODE (Full Cloud)
- **All Processing:** Cloud-based AI analysis
- **Data Residency:** Data sent to chosen cloud provider
- **Security:** Data masking + encryption before transmission
- **Use Case:** Organizations without strict data residency; cloud-first deployments
- **Example Customers:** Startups, multinational corps with GDPR compliance

**Setup:**
```yaml
ai_provider: "openai"
api_key_env: "OPENAI_API_KEY"
security:
  security_mode: "cloud"
  data_masking: true
  encryption_enabled: true
```

---

## Regional Compliance

### 🇸🇦 Saudi Arabia (Aramco, ADNOC, Oil & Gas)

**Requirements:**
- Data must stay in Saudi Arabia
- PIA (Privacy Impact Assessment) required
- Compliance: SHASANC, Saudi Data Governance Law

**SafetyIQ Setup:**
```yaml
ai_provider: "ollama"  # or "azure" with Saudi endpoint
security:
  security_mode: "air-gapped"
  data_residency_region: "SA"
  encryption_enabled: true
  data_masking: true
```

**Alternative (Azure):**
```yaml
ai_provider: "azure"
azure:
  endpoint: "https://saudi-company.openai.azure.com/"
  deployment: "gpt-4-sa"  # Saudi datacenter
security:
  data_residency_region: "SA"
```

---

### 🇦🇺 Australia (Mining, Manufacturing)

**Requirements:**
- Privacy Act 2024 compliance
- Data Sovereignty: Australian data stays in Australia
- Must support data localization

**SafetyIQ Setup:**
```yaml
ai_provider: "azure"
azure:
  endpoint: "https://company.openai.azure.com/"
  deployment: "gpt-4-au"  # Australia East
security:
  security_mode: "hybrid"
  data_residency_region: "AU"
  encryption_enabled: true
```

**Fallback:**
```yaml
fallback_chain:
  - "ollama"  # Local first
  - "none"    # Rule-based fallback
```

---

### 🇦🇪 UAE (DIFC, Emirates)

**Requirements:**
- DIFC (Dubai International Financial Centre) data protection rules
- UAE Data Protection Law compliance
- No data to US/EU without explicit approval

**SafetyIQ Setup:**
```yaml
ai_provider: "azure"
azure:
  endpoint: "https://company.openai.azure.com/"
  deployment: "gpt-4-uae"  # UAE North
security:
  data_residency_region: "UAE"
```

---

### 🇮🇩 Indonesia (Manufacturing, Palm Oil)

**Requirements:**
- PDP Law (Peraturan Perlindungan Data) compliance
- Data localization encouraged
- Avoid GDPR-like strict regulations but privacy-conscious

**SafetyIQ Setup:**
```yaml
ai_provider: "ollama"  # Recommended: local Ollama
security:
  security_mode: "hybrid"
  data_residency_region: "ID"
  encryption_enabled: true
```

---

## Deployment Architectures

### Architecture 1: On-Premise (Single Server)
```
┌─────────────────────────────────────┐
│   Company Network (Intranet)        │
│                                     │
│  ┌──────────────────────────────┐   │
│  │  SafetyIQ Server             │   │
│  │  + Ollama LLM                │   │
│  │  + PostgreSQL (optional)     │   │
│  │  + Audit Logs (local)        │   │
│  └──────────────────────────────┘   │
│                                     │
│  ↕ (No internet access)             │
│                                     │
│  ✗ Internet Firewall (BLOCKED)      │
└─────────────────────────────────────┘
```

**Setup:**
```bash
# Install on on-premise server (Linux/Ubuntu)
git clone https://github.com/safetyiq/safetyiq.git
cd safetyiq
pip install -r requirements.txt

# Install Ollama locally
curl https://ollama.ai/install.sh | sh
ollama pull mistral

# Configure air-gapped mode
cp config.yaml config-airgapped.yaml
# Edit config-airgapped.yaml: set security_mode: "air-gapped"

# Run SafetyIQ
python app.py --config config-airgapped.yaml
```

---

### Architecture 2: Hybrid (On-Prem + Cloud AI)
```
┌─────────────────────────────────┐
│   Company Network               │
│                                 │
│  ┌─────────────────────────┐    │
│  │  SafetyIQ ML Layer      │    │
│  │  + Risk Scoring         │    │
│  │  + Data Masking         │    │
│  │  + Encryption           │    │
│  └──────────┬──────────────┘    │
│             │                   │
│    [Masked Summary]             │
│             │ HTTPS+TLS         │
└─────────────┼───────────────────┘
              │
              ↓
        ┌─────────────────┐
        │  Azure OpenAI   │
        │  (Cloud LLM)    │
        │                 │
        │  Endpoint:      │
        │  saudi.ai.azure │
        │  .com           │
        └─────────────────┘
```

**Setup:**
```bash
# Install SafetyIQ
pip install safetyiq

# Get Azure OpenAI endpoint & key
export AZURE_ENDPOINT="https://company.openai.azure.com/"
export AZURE_API_KEY="your-secret-key"

# Configure hybrid mode
cat > config.yaml << EOF
ai_provider: "azure"
azure:
  endpoint: $AZURE_ENDPOINT
  deployment: "gpt-4"
security:
  security_mode: "hybrid"
  data_residency_region: "SA"
  encryption_enabled: true
EOF

python app.py --config config.yaml
```

---

### Architecture 3: Kubernetes Cluster (Scalable)
```
┌─────────────────────────────────────────┐
│    Kubernetes Cluster                   │
│    (Private Network)                    │
│                                         │
│  ┌─────────────────────────────────┐   │
│  │  SafetyIQ Deployment (3 replicas)   │
│  │                                 │   │
│  │  Pod 1: SafetyIQ API            │   │
│  │  Pod 2: Ollama LLM              │   │
│  │  Pod 3: Audit Logging           │   │
│  └─────────────────────────────────┘   │
│              ↓                          │
│  ┌─────────────────────────────────┐   │
│  │  Persistent Volumes             │   │
│  │  - audit_logs.json              │   │
│  │  - encryption_keys (sealed)     │   │
│  │  - incident_data                │   │
│  └─────────────────────────────────┘   │
└─────────────────────────────────────────┘
         Egress: ✗ BLOCKED
         Ingress: Company VPN only
```

**Deployment:**
```yaml
# kubernetes/safetyiq-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: safetyiq
spec:
  replicas: 3
  template:
    spec:
      containers:
      - name: safetyiq
        image: safetyiq:1.0-enterprise
        env:
        - name: SAFETYIQ_ENCRYPTION_KEY
          valueFrom:
            secretKeyRef:
              name: safetyiq-secrets
              key: encryption-key
        volumeMounts:
        - name: audit-logs
          mountPath: /app/audit_logs
      volumes:
      - name: audit-logs
        persistentVolumeClaim:
          claimName: audit-logs-pvc
```

---

## Installation & Setup

### Prerequisites

- **Python:** 3.9+
- **OS:** Linux (Ubuntu 20.04+), macOS, or Windows with WSL2
- **Hardware:** 
  - Minimum: 2 CPU, 4GB RAM, 10GB disk (local only)
  - Recommended: 8 CPU, 16GB RAM, 50GB SSD (with Ollama)

### Step 1: Install SafetyIQ

```bash
# Clone repository
git clone https://github.com/safetyiq/safetyiq.git
cd safetyiq

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Optional: Install cryptography for encryption
pip install cryptography

# Optional: Install Ollama for air-gapped mode
curl https://ollama.ai/install.sh | sh
```

---

### Step 2: Configure Security

**For AIR-GAPPED (Most Secure):**
```bash
# Generate encryption key
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

# Export key
export SAFETYIQ_ENCRYPTION_KEY="your-generated-key"

# Copy & edit config
cp config.yaml config-airgapped.yaml

# Edit config-airgapped.yaml:
# ai_provider: "ollama"
# security_mode: "air-gapped"
# encryption_enabled: true
```

**For HYBRID (Cloud AI + Masked Data):**
```bash
# Get API key from your cloud provider
export AZURE_OPENAI_API_KEY="your-api-key"

# Configure
cat > config.yaml << EOF
ai_provider: "azure"
azure:
  endpoint: "https://your-company.openai.azure.com/"
  deployment: "gpt-4"
security:
  security_mode: "hybrid"
  data_residency_region: "SA"
EOF
```

---

### Step 3: Run SafetyIQ

**Standalone Mode:**
```bash
python safetyiq.py --config config.yaml
```

**API Server Mode:**
```bash
python api_server.py --port 5000 --config config.yaml
# Access at http://localhost:5000/
```

**Docker Container:**
```bash
docker build -t safetyiq:1.0 .
docker run -e SAFETYIQ_ENCRYPTION_KEY="your-key" \
           -v ./audit_logs:/app/audit_logs \
           -p 5000:5000 \
           safetyiq:1.0
```

---

## Data Residency Controls

SafetyIQ includes built-in data residency checks to prevent compliance violations.

### Automatic Checks

```python
from security import SecurityManager

security = SecurityManager({
    "data_residency_region": "SA"  # Saudi Arabia
})

# This will WARN if provider violates residency
residency_check = security.check_data_residency(
    provider="openai",  # US-based
    data="Incident at facility in Saudi Arabia..."
)

if not residency_check["compliant"]:
    print(residency_check["warning"])
    # Output: "⚠️  Data residency violation: openai (US) cannot process Saudi Arabia data..."
```

### Supported Regions

| Region | Code | Recommended Provider | Alternative |
|--------|------|----------------------|-------------|
| Saudi Arabia | SA | Ollama, Azure Saudi | None (strict) |
| UAE | UAE | Ollama, Azure UAE | None (strict) |
| Australia | AU | Ollama, Azure AU | Anthropic (maybe) |
| Indonesia | ID | Ollama | Azure Indonesia |
| Europe (GDPR) | EU | Ollama, Anthropic | Azure EU |

---

## BYOK (Bring Your Own Key)

For enterprises requiring encryption key management:

### Generate Your Key

```bash
# Generate with Python
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

# Output: e5c9a5e1fc529b988f5c06466b9d4d4a0000937a70ddd4711f9ff32105fec333

# Store in secure location (AWS Secrets Manager, HashiCorp Vault, etc.)
```

### Set Up Key Management

**Option 1: Environment Variable**
```bash
export SAFETYIQ_ENCRYPTION_KEY="your-key"
python safetyiq.py
```

**Option 2: AWS Secrets Manager**
```python
import boto3
import os

secrets_client = boto3.client('secretsmanager')
secret = secrets_client.get_secret_value(SecretId='safetyiq/encryption-key')
os.environ['SAFETYIQ_ENCRYPTION_KEY'] = secret['SecretString']
```

**Option 3: HashiCorp Vault**
```python
import hvac

client = hvac.Client(url='https://vault.company.com')
secret = client.secrets.kv.read_secret_version(path='safetyiq/encryption')
os.environ['SAFETYIQ_ENCRYPTION_KEY'] = secret['data']['data']['key']
```

---

## Audit & Compliance

### Audit Log Format

SafetyIQ logs all security-relevant actions locally:

```json
[
  {
    "timestamp": "2024-04-27T12:34:56Z",
    "action": "analyze",
    "user": "system",
    "data_hash": "sha256:abc123...",
    "provider": "ollama",
    "success": true,
    "security_mode": "air-gapped",
    "encryption_used": true
  },
  {
    "timestamp": "2024-04-27T12:35:10Z",
    "action": "access",
    "user": "admin@company.com",
    "data_hash": "sha256:def456...",
    "provider": "none",
    "success": true,
    "security_mode": "air-gapped",
    "encryption_used": true
  }
]
```

### SOC2 Alignment

SafetyIQ enterprise supports SOC2 Type II certification:

| Control | Implementation |
|---------|---|
| **Access Control** | Air-gapped: no external access; Hybrid: API authentication + TLS |
| **Encryption** | AES-256 for data at rest; TLS 1.2+ for data in transit |
| **Audit Logging** | All actions logged with timestamps, users, data hashes |
| **Data Residency** | Configurable checks prevent non-compliant data transmission |
| **Key Management** | BYOK support; keys never stored in code |

### ISO 27001 Alignment

- **A.8.3:** Encryption of sensitive data before cloud transmission ✅
- **A.9.4:** Access control with audit logging ✅
- **A.10.1:** Information classification (masking rules) ✅
- **A.13.1.3:** Data residency controls ✅

### PCI-DSS Compliance

For companies processing incident data with embedded PII:
- Data masking removes names, emails, phone numbers
- Encryption protects data in motion & at rest
- Audit logs track access

---

## Troubleshooting

### Issue: "Cryptography library not installed"

**Solution:**
```bash
pip install cryptography==41.0.0
```

### Issue: Ollama fails to connect (air-gapped mode)

**Solution:**
```bash
# Ensure Ollama is running
ollama serve

# In another terminal, test connection
python -c "from providers import OllamaProvider; p = OllamaProvider(); print(p.test_connection())"

# Should return: True
```

### Issue: Data residency warning triggered

**Solution:**
Check your config:
```yaml
security:
  data_residency_region: "SA"  # Correctly set?
  
ai_provider: "ollama"  # Use local provider for strict residency
```

### Issue: Audit logs not being written

**Solution:**
```bash
# Check audit log path has write permissions
chmod 755 /path/to/safetyiq/

# Verify config points to correct path
cat config.yaml | grep audit_log_path

# Test manually
python -c "from security import SecurityManager; s = SecurityManager({'audit_log_path': 'test.json'}); s.audit_log('test', 'user', 'hash')"
```

---

## Support & Legal

**Documentation:** https://safetyiq.io/docs/enterprise  
**Security Issues:** security@safetyiq.io (responsible disclosure)  
**License:** MIT (open source, use freely)  
**Commercial Support:** Available for enterprise customers

---

_Version: SafetyIQ 1.0 Enterprise | Last Updated: 2024-04-27_
