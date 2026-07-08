# **Development Plan: Alta HQ AI Voice Agent Builder**

This project plan details the specific modules, sequence of implementation tasks, mock architecture, and verification tests required to deliver the AI Voice Agent Builder MVP within the 3-day constraint, satisfying all rules in constitution.md and functional specifications in spec.md.

## **1\. Directory & File Architecture**

To maintain high modularity, testability, and clean separation of concerns, the project will be structured as follows:

alta-agent-builder/  
├── app/  
│   ├── \_\_init\_\_.py  
│   ├── config.py         \# Environment variables and API keys  
│   ├── schemas.py        \# Core Pydantic Models (Single Source of Truth)  
│   ├── database.py       \# SQLite engine, session handling, and state revisions  
│   ├── builder.py        \# Meta-Builder LLM mutations & System Prompt Compiler  
│   ├── voice.py          \# Vapi API Client wrapper (with simulation fallback)  
│   └── main.py           \# FastAPI Web Application (Chat, Call Dispatch, Webhooks)  
├── frontend/  
│   └── app.py            \# Streamlit Interactive Dual-Pane UI  
├── tests/  
│   ├── \_\_init\_\_.py  
│   ├── test\_schemas.py   \# Pydantic schema validation tests  
│   ├── test\_builder.py   \# Meta-Builder structured output & mutation tests  
│   └── test\_webhooks.py  \# Mock Vapi webhook payload processing tests  
├── .env.example          \# Template for required API keys (OpenAI, Vapi)  
├── requirements.txt      \# Project Python dependencies  
├── run.sh                \# Shell script to boot FastAPI and Streamlit concurrently  
└── README.md             \# Setup guide, architecture diagram, and Loom link

## **2\. Pydantic Schemas & Data Contracts (schemas.py)**

To ensure a strict **Spec-Driven Validation (Article I)**, the data models are defined using explicit types and descriptions.

\# app/schemas.py  
from pydantic import BaseModel, Field  
from typing import List, Literal, Optional

class QualificationCriteria(BaseModel):  
    question: str \= Field(  
        ...,   
        description="The qualification question the agent must ask"  
    )  
    expected\_criteria: str \= Field(  
        ...,   
        description="The criteria defining a qualified response"  
    )

class BookingToolConfig(BaseModel):  
    provider: Literal\["calendly", "hubspot", "custom"\] \= Field(  
        default="calendly",  
        description="The tool used for calendar booking"  
    )  
    booking\_url: str \= Field(  
        ...,   
        description="The destination booking link"  
    )

class VoiceAgentSpec(BaseModel):  
    agent\_id: str \= Field(..., description="Unique UUID for this generated agent")  
    agent\_name: str \= Field(..., description="Public name of the AI agent")  
    company\_name: str \= Field(..., description="Company representation context")  
    business\_context: str \= Field(..., description="Core business description and context")  
    agent\_goal: str \= Field(..., description="The dynamic outcome target of the call")  
    tone: Literal\["professional", "friendly", "energetic", "empathetic"\] \= Field(default="friendly")  
    qualification\_pipeline: List\[QualificationCriteria\] \= Field(default=\[\])  
    booking\_config: Optional\[BookingToolConfig\] \= Field(default=None)

class ChatSessionState(BaseModel):  
    session\_id: str  
    current\_spec: Optional\[VoiceAgentSpec\] \= None  
    chat\_history: List\[dict\] \= \[\]  \# List of {"role": "user"/"assistant", "content": "..."}

## **3\. Implementation Sequence & Daily Milestones**

### **Day 1: Schema, SQLite Persistence & Meta-Builder Chat (US1 \- Priority: P1)**

* **Task 1.1: Dependency & Config Setup**  
  * Initialize python environment and install requirements: fastapi, uvicorn, streamlit, openai, pydantic, sqlalchemy.  
  * Implement app/config.py to read .env keys.  
  * Implement app/schemas.py with core models.  
* **Task 1.2: SQLite Database Integration (app/database.py)**  
  * Create a simple SQLAlchemy schema to store session state and configuration revisions.  
  * Save a new revision row (with timestamp and revision ID) every time VoiceAgentSpec is updated.  
  * Write basic tests (tests/test\_schemas.py) to verify serialization and deserialization of the spec to/from SQLite.  
* **Task 1.3: Meta-Builder Logic (app/builder.py)**  
  * Implement the LLM orchestrator using OpenAI Structured Outputs.  
  * Instruct the LLM to return BOTH chat\_reply (natural text explanation) and the mutated updated\_spec (valid VoiceAgentSpec object).  
  * Ensure the LLM respects existing configuration states and only edits the fields the user asks for (preventing state drift).  
* **Task 1.4: FastAPI Builder Chat Endpoint (app/main.py)**  
  * Expose POST /api/builder/chat.  
  * Integrate SQLite database so the session and history are maintained properly.  
* **Task 1.5: Streamlit Dual-Pane Layout (frontend/app.py)**  
  * Implement a sidebar containing the chat workspace on the left.  
  * Render the active structured schema in real-time as a beautiful formatted JSON on the right.  
  * **Day 1 Verification Gate**: Submit chat commands (e.g. "Change her name to Maria") and verify that the JSON preview on the right instantly reflects "Maria".

### **Day 2: System Prompt Compiler & Webhook Simulator (US3 \- Priority: P2)**

* **Task 2.1: System Prompt Compiler (app/builder.py)**  
  * Implement compile\_vapi\_prompt(spec: VoiceAgentSpec) \-\> str which transforms the current configuration into a deterministic, step-by-step system instruction prompt.  
  * Ensure the prompt specifies asking qualification questions one by one and waiting for user answers before evaluating criteria.  
* **Task 2.2: Vapi Integration layer & Webhook Web Service (app/voice.py & app/main.py)**  
  * Define base abstract VoiceService layer.  
  * Expose webhook endpoint POST /api/webhook/vapi to handle callbacks.  
  * Implement webhook handler for tool actions (book\_meeting). The handler logs the booking details and transitions SQLite session status to "Qualified & Booked".  
* **Task 2.3: Frontend Webhook simulation suite**  
  * Build a "Simulator Console" in the right-pane of the Streamlit UI.  
  * Add controls to trigger simulated events (e.g., "Simulate Call Started", "Simulate Lead Passed Qualification", "Simulate Meeting Booked Tool Call").  
  * When simulated, send mock POST requests to /api/webhook/vapi using Python requests, and display the backend outcomes, database updates, and simulated HubSpot/CRM synced logs on the Streamlit screen.  
  * **Day 2 Verification Gate**: Run pytest tests/test\_webhooks.py to ensure mock payload handling returns clean acknowledgements and updates the state.

### **Day 3: Browser Call Dispatch & Project Polish (US2 \- Priority: P3)**

* **Task 3.1: Browser Call Integration (app/main.py, frontend/app.py)**  
  * Implement Vapi Web SDK bootstrap token generation using the current spec revision.  
  * Construct the assistant payload dynamically by injecting:  
    * The compiled system prompt.  
    * The structured book\_meeting tool parameters.  
    * The current browser-call session context.  
* **Task 3.2: Start Web Call Button**  
  * In the right-pane of the Streamlit UI, add a `Start Web Call` action that loads the browser widget.  
  * On click, call FastAPI Endpoint POST /api/voice/generate-web-token which prepares the browser-call session and Vapi Web SDK bootstrap payload.  
  * Handle browser permission and SDK-load failures gracefully with clear error-handling boundaries to ensure the UI does not crash.  
* **Task 3.3: Developer Polish, Loom Video & Readme**  
  * Create README.md containing clear architecture descriptions, setup commands, and architectural explanations of the Spec-Driven model.  
  * Record a 4-minute high-quality Loom Video demonstrating:  
    1. Creating the agent via Builder Chat.  
    2. Updating the qualification criteria via Chat and observing the live JSON updates.  
    3. Simulating webhook flows.  
    4. Starting a live browser call and confirming microphone access and call state.

## **4\. Test & Verification Plan**

\+-------------------+----------------------------+------------------------------------------+  
| Test Suite        | Target                     | Verification Objective                   |  
\+-------------------+----------------------------+------------------------------------------+  
| test\_schemas.py   | app/schemas.py             | Validates Pydantic types, ensures        |  
|                   |                            | correct default values for agent tone.   |  
\+-------------------+----------------------------+------------------------------------------+  
| test\_builder.py   | app/builder.py             | Ensures the OpenAI structured output     |  
|                   |                            | parses and mutates specifications        |  
|                   |                            | cleanly without corrupting untouched fields. |  
\+-------------------+----------------------------+------------------------------------------+  
| test\_webhooks.py  | app/main.py (FastAPI)      | Feeds mock payloads to /webhook/vapi.    |  
|                   |                            | Asserts SQLite DB states transition      |  
|                   |                            | to 'Qualified & Booked' after tool call.|  
\+-------------------+----------------------------+------------------------------------------+

### **Mock Webhook Payload Example for testing:**

{  
  "message": {  
    "type": "tool-calls",  
    "call": {  
      "id": "mock-call-123",  
      "customer": { "number": "+1234567890" }  
    },  
    "toolCalls": \[  
      {  
        "name": "book\_meeting",  
        "args": {  
          "lead\_name": "Test Lead",  
          "lead\_email": "test@alta.ai",  
          "selected\_time": "Tomorrow 4 PM"  
        }  
      }  
    \]  
  }  
}  
