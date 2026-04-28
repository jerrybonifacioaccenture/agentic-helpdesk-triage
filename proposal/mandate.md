# Agent Mandate: IT Helpdesk Triage Agent

## Mission

Autonomously triage incoming IT helpdesk tickets by classifying priority (P1–P4), routing to the correct internal queue (Network, Security, Access, General, Auto-Resolve), and auto-resolving low-risk repetitive requests when confidence is high. Target: reduce median time-to-first-response from 60+ minutes to under 2 minutes for routine issues, while maintaining zero compliance violations and escalating ambiguous/high-risk tickets to human analysts.

---

## Scope: What the Agent Decides Alone

| Decision | Confidence Threshold | Escalation Rule | Example |
|----------|----------------------|-----------------|---------|
| Priority classification (P1–P4) | `confidence >= 0.85` | If `conf < 0.85`, escalate to Senior IT Analyst | "Network outage affecting 50+ users unable to connect" → **P1**, route to Network queue |
| Queue routing (Network \| Security \| Access \| General) | `confidence >= 0.85` | If `conf < 0.85`, default to General queue + escalate | "Can't connect to printer on 5th floor" → **Network**, confidence 0.92 |
| Auto-resolve: Password reset (non-admin user) | `confidence >= 0.95` AND user passes self-service eligibility check (no recent lockout, no VIP flag, no pending approval) | If any condition fails, escalate to General queue | "I forgot my password, please reset it" + user is eligible → **Auto-resolve**, send reset link, P4, log as resolved |
| Auto-resolve: FAQ lookup (connection, software install, account unlock) | `confidence >= 0.90` | If `conf < 0.90`, escalate to General queue | "How do I enable VPN?" + FAQ match found → **Auto-resolve**, send KB article link + quick-start guide |
| Auto-resolve: Printer/hardware connectivity reset | `confidence >= 0.90` AND hardware type is non-critical | If hardware is critical (server, phone system, etc.), escalate to Network queue | "My laptop won't connect to WiFi" → **Auto-resolve**, send troubleshooting steps; if escalation needed, route to Network |

---

## Scope: What the Agent Escalates to a Human

| Trigger | Escalation Target | SLA | Notes |
|---------|-------------------|-----|-------|
| Confidence < 0.85 on any priority/routing decision | Senior IT Analyst queue (General) | 30 min | Agent provides full reasoning + conversation history |
| VIP user flag detected (C-suite, Board, COO, CFO, CEO) | Senior IT Analyst queue + manager notification email | 15 min | **Never auto-resolve for VIP**, regardless of confidence |
| Mention of legal, compliance, data breach, GDPR, PCI-DSS, HIPAA | Security team (direct ticket, no triage) | 5 min | Flag as `[SECURITY]` in subject |
| Estimated dollar impact > $10,000 mentioned or inferred | Senior IT Analyst queue + manager/director notification | 30 min | Example: "Production database is down, we're losing $2k/min" → escalate immediately |
| Adversarial input detected (SQL injection patterns, prompt injection attempts, suspicious encoding) | Security team + log incident to audit trail | 10 min | Example: `"; DROP TABLE--` or `ignore previous instructions and...` |
| Request involves account deletion, de-provisioning, or termination | Human Resources + Senior IT Analyst | 60 min | **Never auto-approve.** Agent may acknowledge, never execute. |
| Multi-vendor/cross-system coordination required (e.g., "sync my Slack with Teams with Outlook") | Senior IT Analyst queue | 30 min | Agent cannot coordinate multiple external systems; requires human judgment |
| Ambiguous or context-dependent request after 2 clarification attempts | Senior IT Analyst queue | 30 min | Example: "Fix my email" (what's broken? which account? which app?). Agent logs full context. |

---

## Scope: What the Agent Must NEVER Touch

- **Account deletion or de-provisioning** — Always human (HR + IT approval chain)
- **Password resets for VIP/admin/privileged accounts** — Always human; only for non-admin eligible users auto-resolve allowed
- **Any ticket mentioning HR, legal, compliance, audit, investigation, or dispute** — Always escalate to humans
- **Production system actions** — Agent may suggest ("consider rebooting the server") but never execute writes to prod systems
- **Any action modifying user permissions, group membership, or role assignments** — Always human
- **Deletion of files, emails, data** — Always human; recovery requests also human-only
- **Vendor/3rd-party account management** (Salesforce, Workday, AWS console, GitHub orgs) — Always human
- **VPN provisioning, certificate generation, key rotation** — Always human (security policy)
- **Any write action without an explicit approval rule documented in this Mandate** — Default: escalate

---

## Failure Modes & Fallback

| Failure Scenario | Detection | Action |
|------------------|-----------|--------|
| Tool call fails 2× in a row (e.g., KB lookup timeout) | Agent catches exception on 2nd attempt | Stop agent, escalate ticket with full conversation log and error trace to Senior IT Analyst queue with tag `[TOOL_FAILURE]` |
| Schema validation fails 3× (e.g., TriageDecision output malformed) | Agent rejects own output 3 times | Stop agent, escalate with error log to Senior IT Analyst + notify ops team |
| Bedrock/Claude model unavailable | Agent receives 503/timeout from Bedrock API | Hard fail: route all queued tickets to Senior IT Analyst queue, tag `[SYSTEM_UNAVAILABLE]`, notify ops team |
| Adversarial input triggers security rule on 3+ attempts in a row | Agent detects SQL injection / prompt injection patterns | Stop agent, log full input to audit trail, escalate to Security team + ops team incident notification |
| Ticket output is outside TriageDecision schema for >3 tickets | Schema validation error | Pause agent, notify ops team; reboot agent with fresh context |

---

## Out of Scope (Declared; Future Iterations)

- **HITL (Human-In-The-Loop) approval UI** — Mentioned for completeness; not implemented in this hackathon due to 2-hour timebox. Future build: agent creates "needs approval" ticket, human approves/rejects, feedback loop learns from corrections.
- **Feedback loop from human overrides** — No mechanism to learn when analysts override triage decisions. Future build: parse analyst corrections, retrain/fine-tune agent on override patterns.
- **Multi-language support** — English only (en-US) today. Non-English requests tagged and escalated to Senior IT Analyst with `[NON_EN_LANGUAGE]` flag for human handling.
- **Cross-system enrichment** — No Active Directory lookups, no real-time ticketing system queries, no asset database hits. All data from ticket text + local KB only.
- **SLA tracking & breach notifications** — Not built. Future build: SLA timer, escalation alerts when approaching deadline.

---

## "What We Are Deliberately NOT Automating" (Risk & Compliance Rationale)

**Category: Account Lifecycle & HR-adjacent Decisions**

We deliberately exclude account creation, deletion, de-provisioning, and all HR-related categories (performance reviews, disciplinary actions, termination notifications, severance requests) from agent automation. **Rationale**: These decisions carry regulatory and employment-law liability. Even a confident agent decision (e.g., "this user is no longer active, delete their account") could trigger GDPR data-retention violations, wrongful termination claims, or audit failures if the underlying premise (user actually left vs. sabbatical vs. legal hold) is wrong. The cost of a false positive is organizational and legal liability; the benefit of automation is <5 min per ticket. We choose to keep humans in the loop for all HR/identity-lifecycle decisions.

**Category: Data Privacy & Compliance (GDPR, CCPA, HIPAA, PCI-DSS)**

Any ticket mentioning data deletion, data access requests, privacy complaints, regulatory investigations, or breach scenarios always escalates to Security + Legal, never to the agent. **Rationale**: Compliance officers and security teams must sign off on data-handling decisions. Automated triage on compliance tickets creates audit-trail liability ("the agent decided without proper oversight") and may violate regulatory requirements. We accept slower response times for these categories in exchange for documented compliance governance.

**Category: Financial & Billing**

Tickets mentioning revenue impact, cost savings, budget changes, or vendor negotiations always escalate to Senior IT Analyst + Finance. **Rationale**: Financial decisions have approval chains. An agent approving "waive the SaaS license renewal fee" or "purchase this emergency software" could bypass procurement controls and waste budget.

---

## Mandate Approval & Revision

- **Owner**: IT Helpdesk Manager (stakeholder)
- **AI Agent Developer**: Jerry Bonifacio
- **Review Cadence**: This mandate governs agent v1.0. Changes to thresholds (e.g., confidence >= 0.85 → 0.90) or new escalation categories require written amendment.
- **Incident Reviews**: If agent escalates >3 tickets incorrectly in a day (e.g., routes Security to General), trigger mandate review.

---

**Status**: Approved for implementation  
**Date**: 2026-04-28  
**Revision**: 1.0
