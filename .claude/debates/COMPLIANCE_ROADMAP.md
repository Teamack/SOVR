# SOVR Compliance Roadmap

**Document Version:** 1.0
**Date:** December 6, 2025
**Prepared By:** Safety Officer (Debate Persona)

---

## Executive Summary

This document outlines the certification path for SOVR to achieve enterprise-grade, government-ready compliance. The roadmap prioritizes certifications that maximize market access while building toward defense-grade security.

---

## Certification Priority Order

```
Month 0    Month 3    Month 6    Month 9    Month 12   Month 18   Month 24
  │          │          │          │          │          │          │
  ▼          ▼          ▼          ▼          ▼          ▼          ▼
START → SOC 2 T1 → ──────── → SOC 2 T2 → ──────── → FedRAMP → ──────→ CMMC
        (Ready)              (Complete)              (Auth)        (Cert)
```

---

## Phase 1: SOC 2 Type I (Months 1-3)

### Objective
Demonstrate that security controls exist and are designed appropriately.

### Requirements

| Trust Service Criteria | Control | SOVR Implementation |
|----------------------|---------|---------------------|
| **CC6.1** - Logical Access | Authentication required | AuthManager with token-based auth |
| **CC6.2** - Access Provisioning | Role-based access | RBAC with admin/developer/viewer roles |
| **CC6.3** - Access Revocation | Session termination | revoke_session() method |
| **CC6.6** - System Boundaries | Sandbox isolation | SecureSandbox with process isolation |
| **CC7.1** - Detection | Health monitoring | OracleAnalyzer with scoring |
| **CC7.2** - Monitoring | Audit logging | AuditLog with hash chains |
| **CC8.1** - Change Control | Version control | Git integration, event logging |

### Action Items

| Task | Owner | Deadline | Est. Cost |
|------|-------|----------|-----------|
| Select SOC 2 auditor | Admin | Week 2 | - |
| Complete control documentation | Dev | Week 4 | - |
| Remediate identified gaps | Dev | Week 8 | - |
| Pre-assessment | Auditor | Week 10 | $10K |
| Type I Assessment | Auditor | Week 12 | $25K |

### Estimated Investment: $35,000 - $50,000

---

## Phase 2: SOC 2 Type II (Months 4-9)

### Objective
Prove that security controls operate effectively over time (minimum 6 months).

### Requirements
- All Type I controls operating for 6+ months
- Evidence collection for audit period
- Continuous monitoring and logging
- Incident response demonstrated (even if no incidents)

### Action Items

| Task | Owner | Deadline | Est. Cost |
|------|-------|----------|-----------|
| Implement monitoring dashboards | Dev | Month 4 | - |
| Weekly control validation | DevOps | Ongoing | - |
| Evidence collection automation | Dev | Month 5 | - |
| Type II Assessment | Auditor | Month 9 | $35K |

### Estimated Investment: $35,000 - $50,000

---

## Phase 3: FedRAMP Moderate (Months 9-18)

### Objective
Achieve Authorization to Operate (ATO) for federal civilian agencies.

### Requirements

#### NIST 800-53 Control Families (Moderate Baseline)

| Family | Controls | Current Status | Gap |
|--------|----------|---------------|-----|
| Access Control (AC) | 22 | 60% | 40% |
| Awareness Training (AT) | 4 | 0% | 100% |
| Audit (AU) | 12 | 75% | 25% |
| Security Assessment (CA) | 9 | 10% | 90% |
| Config Management (CM) | 11 | 40% | 60% |
| Contingency Planning (CP) | 13 | 0% | 100% |
| Identification (IA) | 11 | 60% | 40% |
| Incident Response (IR) | 10 | 10% | 90% |
| Maintenance (MA) | 6 | 0% | 100% |
| Media Protection (MP) | 8 | 30% | 70% |
| Physical (PE) | 20 | 0% | 100%* |
| Planning (PL) | 9 | 20% | 80% |
| Personnel (PS) | 8 | 0% | 100% |
| Risk Assessment (RA) | 6 | 30% | 70% |
| System Acquisition (SA) | 22 | 10% | 90% |
| System Protection (SC) | 44 | 40% | 60% |
| System Integrity (SI) | 16 | 50% | 50% |

*Physical controls may be inherited from cloud provider if SaaS deployment

### FIPS 140-3 Cryptography (MANDATORY)

The current `sovr-core/crypto` implementation uses placeholder cryptography. For FedRAMP:

| Current | Required | Implementation |
|---------|----------|----------------|
| hashlib.sha256 | FIPS-validated SHA-256 | Use cryptography library with OpenSSL FIPS |
| XOR placeholder | AES-256-GCM | Use cryptography.hazmat with FIPS mode |
| PBKDF2 | FIPS-validated KDF | Verify OpenSSL FIPS linkage |
| os.urandom | DRBG | Verify OS CSPRNG is FIPS |

### Action Items

| Task | Owner | Deadline | Est. Cost |
|------|-------|----------|-----------|
| Select 3PAO (Third Party Assessment Org) | Admin | Month 9 | - |
| Engage FedRAMP PMO | Admin | Month 9 | - |
| Complete System Security Plan | Security | Month 10 | $20K |
| Implement missing controls | Dev | Month 12 | $100K |
| FIPS crypto implementation | Dev | Month 11 | $30K |
| Vulnerability scanning | 3PAO | Month 13 | $15K |
| Penetration testing | 3PAO | Month 14 | $40K |
| Initial assessment | 3PAO | Month 15 | $80K |
| Remediation | Dev | Month 16 | $30K |
| Final assessment | 3PAO | Month 17 | $50K |
| JAB/Agency review | FedRAMP | Month 18 | - |

### Estimated Investment: $300,000 - $500,000

---

## Phase 4: CMMC Level 2 (Months 12-24)

### Objective
Achieve Cybersecurity Maturity Model Certification for DoD supply chain.

### Requirements
CMMC Level 2 aligns closely with NIST 800-171 (110 practices).

| Domain | Practices | Alignment with FedRAMP |
|--------|-----------|----------------------|
| Access Control | 22 | 90% overlap |
| Awareness Training | 3 | Same |
| Audit | 9 | 100% overlap |
| Config Management | 9 | 85% overlap |
| Identification | 11 | 100% overlap |
| Incident Response | 3 | Subset |
| Maintenance | 6 | 100% overlap |
| Media Protection | 9 | 90% overlap |
| Personnel | 2 | Same |
| Physical | 6 | Inherited |
| Recovery | 2 | Subset of CP |
| Risk Management | 3 | Subset of RA |
| Security Assessment | 4 | Subset of CA |
| Situational Awareness | 1 | New (threat intel) |
| System Protection | 16 | 85% overlap |
| System Integrity | 7 | 90% overlap |

### Key CMMC-Specific Requirements

1. **CUI Handling**
   - Controlled Unclassified Information marking
   - Encryption in transit (TLS 1.2+) and at rest (AES-256)
   - Access limited to authorized personnel

2. **Threat Intelligence**
   - Integration with threat feeds (air-gap alternative: periodic update)
   - Correlation of events with known threat patterns

3. **Supply Chain Risk**
   - SBOM (Software Bill of Materials)
   - Dependency vulnerability tracking
   - Third-party component attestation

### Action Items

| Task | Owner | Deadline | Est. Cost |
|------|-------|----------|-----------|
| Gap assessment against 800-171 | Security | Month 12 | $10K |
| SBOM generation | Dev | Month 13 | - |
| CUI handling procedures | Security | Month 14 | - |
| Select C3PAO (CMMC assessor) | Admin | Month 18 | - |
| Pre-assessment | C3PAO | Month 20 | $15K |
| Remediation | Dev | Month 22 | $20K |
| Certification assessment | C3PAO | Month 24 | $40K |

### Estimated Investment: $75,000 - $125,000

---

## Phase 5: Advanced Certifications (24+ Months)

### FedRAMP High

For systems handling highly sensitive data:
- Additional 50+ controls beyond Moderate
- More rigorous testing
- Estimated additional cost: $150K-$300K

### CMMC Level 3

For DoD programs with higher security requirements:
- Additional practices beyond Level 2
- Government-led assessment
- Estimated additional cost: $100K-$200K

### Common Criteria (EAL4+)

For international/NATO deployments:
- Formal security model
- Independent testing laboratory
- 12-24 months evaluation
- Estimated cost: $400K-$1M

---

## Budget Summary

| Certification | Timeline | Cost Range |
|--------------|----------|------------|
| SOC 2 Type I | 3 months | $35K - $50K |
| SOC 2 Type II | +6 months | $35K - $50K |
| FedRAMP Moderate | +9 months | $300K - $500K |
| CMMC Level 2 | +6 months | $75K - $125K |
| **TOTAL (All)** | **24 months** | **$445K - $725K** |

### Optional Advanced Certifications

| Certification | Additional Cost |
|--------------|-----------------|
| FedRAMP High | +$150K - $300K |
| CMMC Level 3 | +$100K - $200K |
| Common Criteria | +$400K - $1M |

---

## Resource Requirements

### Personnel

| Role | FTE | Duration | Notes |
|------|-----|----------|-------|
| Security Engineer | 1.0 | 24 months | Control implementation |
| Compliance Manager | 0.5 | 24 months | Documentation, auditor liaison |
| DevSecOps Engineer | 1.0 | 18 months | Automation, monitoring |
| Technical Writer | 0.5 | 12 months | SSP, policies, procedures |

### Tools

| Tool | Purpose | Est. Annual Cost |
|------|---------|-----------------|
| Vulnerability Scanner | Continuous scanning | $5K - $20K |
| SIEM | Log aggregation, alerting | $10K - $50K |
| GRC Platform | Compliance management | $10K - $30K |
| Penetration Testing | Annual testing | $20K - $50K |

---

## Risk Factors

### High Risk

| Risk | Mitigation |
|------|------------|
| FIPS crypto implementation delay | Start early, engage specialists |
| Auditor availability | Book 3-6 months in advance |
| Control gaps discovered late | Continuous self-assessment |

### Medium Risk

| Risk | Mitigation |
|------|------------|
| Personnel turnover | Document everything, cross-train |
| Scope creep | Freeze feature development during certification |
| Budget overrun | 20% contingency in all estimates |

### Low Risk

| Risk | Mitigation |
|------|------------|
| FedRAMP PMO delays | Maintain communication, be patient |
| Technology changes | Abstract implementations, use interfaces |

---

## Success Criteria

| Milestone | Success Indicator | Date |
|-----------|------------------|------|
| SOC 2 Type I | Report issued | Month 3 |
| SOC 2 Type II | Report issued | Month 9 |
| FedRAMP Moderate | ATO granted | Month 18 |
| CMMC Level 2 | Certificate issued | Month 24 |
| First Federal Customer | Contract signed | Month 20 |
| First DoD Customer | Contract signed | Month 26 |

---

## Appendix: Recommended Vendors

### SOC 2 Auditors
1. A-LIGN (Fast, tech-focused)
2. Schellman (DoD experience)
3. Coalfire (FedRAMP specialists)

### FedRAMP 3PAOs
1. Coalfire (Largest, most experience)
2. Kratos SecureInfo
3. Schellman

### CMMC C3PAOs
1. Kratos SecureInfo
2. Red Trident
3. Fortreum

### Security Tools
1. Tenable.io (Vulnerability scanning)
2. Splunk/Elastic (SIEM)
3. Drata/Vanta (GRC automation)

---

*Document generated as part of SOVR Enterprise Evolution Debate*
*Safety Officer: Approved*
