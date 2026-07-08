# **Alta HQ AI Voice Agent Builder Constitution**

## **Core Principles**

### **I. Spec-Driven Validation (Single Source of Truth)**

Every voice agent's state and configuration must be defined by a validated Pydantic model (VoiceAgentSpec). The LLM Meta-Builder must never output unstructured text to configure the agent; instead, it must perform strictly validated mutations on this central schema. All system actions, compilations, and UI updates must feed directly from this single source of truth.

### **II. Voice Provider Abstraction**

All interactions with voice platforms (e.g., Vapi.ai or Retell AI) must be abstracted behind a clean, provider-agnostic service layer. The system must compiling the Pydantic spec into provider-specific payloads deterministically. A local simulator mode must be supported to allow end-to-end testing and visual flow demonstration without making external API calls.

### **III. Test-First & Simulation Imperatives (NON-NEGOTIABLE)**

Testing must be prioritized from day one. All webhook endpoints, schema transition models, and system prompt compilers must have corresponding test scripts. We enforce a mock-driven strategy where Vapi webhook events (e.g., dynamic tool-calls or status transitions) are simulated locally to verify the entire system behavior offline.

### **IV. Dual-Pane UI & Real-Time Feedback**

The user interface must enforce a strict division of workspaces. The left pane must dedicate itself entirely to the interactive Natural Language Builder Chat. The right pane must visually display the real-time compiled JSON schema of the voice agent. Any modification submitted in the chat must reflect instantly in the schema visualization.

### **V. Anti-Overengineering (KISS)**

We prioritize simplicity over speculative abstraction. Rather than introducing heavy, hard-to-debug agentic frameworks (e.g., LangChain or complex multi-agent layers), we utilize direct OpenAI/Anthropic SDKs with Structured Outputs. Code must be highly modular, readable, and focused on solving the immediate GTM product goals.

## **Technological Boundaries & Stack Constraints**

### **Backend Runtime**

* **Language**: Python 3.10+ is mandatory.  
* **Framework**: FastAPI for handling incoming chat requests, webhook endpoints, and API logic.  
* **Persistence**: Lightweight state management using local SQLite or file-based JSON storage to minimize external infrastructure dependencies during testing.

### **Frontend Runtime**

* **Library**: Streamlit is the default UI framework. It must be structured efficiently to handle real-time session states, interactive chat inputs, and real-time side-by-side JSON rendering.

## **Development Workflow & Code Quality Gates**

### **Code Quality Standards**

* **English-Only Comments**: To align with global engineering standards, all code comments, docstrings, and developer notes must be written exclusively in English. No Hebrew text is permitted inside the source code files.  
* **Naming Conventions**: Strict adherence to PEP 8 style guidelines for all Python code.  
* **Robust Exceptions**: No raw system-level error traces should reach the user interface. All core operations must utilize error boundaries to capture, log, and display clean fallback messages.

### **Integration Gates**

* Before executing real API calls to Vapi, the compiled prompts must be visually inspected via the right-hand preview panel.  
* Webhook endpoints designed for tool calling (like booking a meeting) must be verified with mock POST payloads prior to full integration.

## **Governance**

This Constitution is the ultimate source of engineering truth for the Alta HQ Home Assignment. It supersedes any ad-hoc design decisions or temporary code hacks. Any modification to the core schemas or integration boundaries requires a formal amendment to this file to prevent State Drift.

All code reviews and iterations must be verified against these articles to ensure structural integrity and compliance with the Spec-Driven Development model.

**Version**: 1.0.0 | **Ratified**: 2026-07-07 | **Last Amended**: 2026-07-07