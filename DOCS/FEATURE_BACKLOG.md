# Feature Backlog

**Project:** Building Agent / POE  
**Maintained:** Living document  
**Priority Levels:** CRITICAL, HIGH, MEDIUM, LOW, FUTURE

---

## Quick Index

- [Context & Personalization](#context--personalization)
- [Performance](#performance)
- [POE Features](#poe-features)
- [Developer Experience](#developer-experience)
- [Advanced Features](#advanced-features)

---

## Context & Personalization

### FR-001: Enhanced Project Context Usage
**Priority:** MEDIUM  
**Category:** UX, Personalization  
**Added:** 2024-12-17  
**Requested by:** Richard  

**Description:**
Kontakt-Modul soll Project-Context stärker nutzen:
- Aktuelle WP-Phase erwähnen ("Wir haben heute WP 1.3 abgeschlossen...")
- User-Name verwenden ("Richards Projekt...")
- Project-Status integrieren ("8 abgeschlossene Komponenten")

**Requirements:**
- Kontakt bezieht session_briefing aktiv ein
- Natürliche Integration (nicht roboterhaft)
- Nur wenn relevant für die Frage

**Related to:** FR-002

---

### FR-002: Sprachliche User-Anpassung
**Priority:** MEDIUM  
**Category:** UX, Personalization  
**Added:** 2024-12-17  
**Requested by:** Richard  

**Description:**
POE passt sich sprachlich dem User an:
- Formell vs. informell (Du vs. Sie)
- Technisch vs. einfach (Fachbegriffe vs. Erklärungen)
- Knapp vs. ausführlich (je nach User-Präferenz)
- Humor-Level (sachlich vs. locker)

**Approach:**
- User-Profile mit Sprach-Präferenzen
- Learning: Kontakt analysiert User-Stil
- Per-User settings in Memory

**POE Context:**
- Wichtig für Familie (Richard vs. Svenja vs. Kinder)
- Jeder hat eigenen Kommunikationsstil
- Carmen (Spanish Tutor) braucht pädagogischen Ton

**Related to:** FR-001

**Estimated Effort:** ~8-12h (WP 2.x)

---

## WP 1.x - Current Sprint

### WP 1.3: Kontakt-Modul Integration ✅
**Status:** COMPLETE  
**Completed:** 2024-12-17  
**Duration:** ~6h  

**Achievements:**
- Module Registry (5 modules)
- Kontakt-Modul (conversational specialist)
- Meister↔Kontakt Interface
- All tests passing
- Production-ready

---

### WP 1.4: Tool Orchestrator Integration ✅
**Status:** COMPLETE  
**Completed:** 2024-12-17  
**Duration:** ~5h  

**Achievements:**
- Tool execution framework
- Brave Search integration
- Web search functional (2000 free/month)
- Tool-need detection (95%+ accuracy)
- Live testing successful

**Phase 1:** ✅ Tool Foundation  
**Phase 2A:** ✅ Brave Search Integration  
**Phase 2B:** ⏹️ Windows-MCP Tools (optional)

---

### WP 1.5: Specialized Module Activation
**Priority:** MEDIUM  
**Status:** PLANNED  
**Estimated:** ~6h  

**Goals:**
- Coder module (qwen2.5-coder:14b)
- Debugger module (error analysis)
- Module selection by task type
- Seamless module switching

**Tasks:**
1. Coder module implementation
2. Debugger module implementation
3. Enhanced module selection
4. Integration tests

---

### WP 1.6: Governance & Memory Activation
**Priority:** MEDIUM  
**Status:** PLANNED  
**Estimated:** ~4h  

**Goals:**
- Activate check_request() in flow
- Bidirectional memory (Meister ↔ Module)
- Decision logging
- Memory persistence

---

### WP 1.7: Performance Optimization
**Priority:** LOW (depends on hardware)  
**Status:** FUTURE  
**Estimated:** Variable  

**Goals:**
- GPU integration (after RTX 4090 upgrade)
- Model optimization
- Caching strategies
- Parallel processing

---

## Performance

### FR-010: GPU Acceleration
**Priority:** HIGH (after hardware)  
**Category:** Performance  
**Added:** 2024-12-17  

**Description:**
Switch from CPU to GPU inference:
- NVIDIA RTX 4090 (24GB VRAM) or RTX 6000 Ada (48GB)
- 10-50x faster inference
- Larger models (32B, 70B)
- Real-time voice (<500ms latency)

**Requirements:**
- Hardware acquisition
- CUDA setup
- Ollama GPU configuration
- Model testing

**Estimated Effort:** ~8h (setup) + hardware cost

---

## POE Features

### FR-100: Multi-User System
**Priority:** HIGH  
**Category:** POE Core  
**Added:** 2024-12-17  

**Description:**
Transform BA → POE for family use:
- User profiles (Richard, Svenja, children)
- Per-user memory and preferences
- Role-based access (admin, user, child)
- Privacy boundaries

**Requirements:**
- Authentication system
- User context switching
- Family policies
- Child protection (CRITICAL)

**Estimated Effort:** ~40h (WP 3.x)

---

### FR-101: Carmen Spanish Tutor
**Priority:** MEDIUM  
**Category:** POE Education  
**Added:** 2024-12-17  

**Description:**
Educational module for Colombian Spanish:
- VHS coursebook integration
- Interactive lessons
- Progress tracking
- Pronunciation support (voice)

**Status:** Concept exists, needs implementation

**Estimated Effort:** ~20h (WP 4.x)

---

### FR-102: 50-100 Specialized Modules
**Priority:** FUTURE  
**Category:** POE Vision  
**Added:** 2024-12-17  

**Description:**
Expand from 5 modules → 50-100 for family life:

**Categories:**
- Education (10-15 modules)
- Productivity (10-15 modules)
- Health & Wellness (8-10 modules)
- Finance (5-8 modules)
- Entertainment (8-10 modules)
- Home Management (10-15 modules)

**Approach:** Incremental, based on family needs

**Estimated Effort:** ~200-400h (WP 5.x-10.x)

---

## Developer Experience

### FR-200: Quick Module Creation
**Priority:** LOW  
**Category:** DevEx  
**Added:** 2024-12-17  

**Description:**
Template/CLI for creating new modules:
```bash
ba create-module --name "MathTutor" --category education
```

Generates:
- Module config in modul_registry.yaml
- Python skeleton
- Test template

**Estimated Effort:** ~4h

---

### FR-201: Module Testing Framework
**Priority:** MEDIUM  
**Category:** DevEx, Quality  
**Added:** 2024-12-17  

**Description:**
Standardized testing for modules:
- Unit tests
- Integration tests
- Response quality metrics
- Performance benchmarks

**Estimated Effort:** ~8h

---

## Advanced Features

### FR-300: Gegenspieler System
**Priority:** LOW  
**Category:** Governance  
**Added:** 2024-12-17  

**Description:**
Two models mutual oversight:
- Model A proposes action
- Model B validates/challenges
- Disagreement resolution
- Critical for POE (child safety)

**Estimated Effort:** ~12h (WP 1.6)

---

### FR-301: Tengo-to-Tengo Federation
**Priority:** FUTURE  
**Category:** POE Network  
**Added:** 2024-12-17  

**Description:**
Connect multiple POE instances:
- Family network
- Shared knowledge (opt-in)
- Privacy-preserving
- Decentralized

**Requirements:**
- P2P protocol
- Encryption
- Access control

**Estimated Effort:** ~60h+ (WP 8.x+)

---

## Template for New Feature Requests

```markdown
### FR-XXX: Feature Name
**Priority:** CRITICAL/HIGH/MEDIUM/LOW/FUTURE  
**Category:** Category  
**Added:** YYYY-MM-DD  
**Requested by:** Name  

**Description:**
Clear description of what the feature does and why it's needed.

**Requirements:**
- Requirement 1
- Requirement 2

**Estimated Effort:** Xh

**Related to:** FR-YYY (optional)
```

---

## Priority Guidelines

**CRITICAL:** Blocks other work, safety-critical  
**HIGH:** Important for next phase, high user value  
**MEDIUM:** Nice to have, improves UX  
**LOW:** Future optimization, edge cases  
**FUTURE:** Vision, long-term goals  

---

**Last Updated:** 2024-12-17  
**Next Review:** After WP 1.4 completion
