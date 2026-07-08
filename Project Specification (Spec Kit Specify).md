# **Technical Specification: Alta HQ AI Voice Agent Builder**

This specification describes the functional requirements, API contracts, schema structures, and technical workflow for the AI Voice Agent Builder platform, strictly complying with the rules set forth in constitution.md.

## **1\. System Architecture Overview**

The system consists of three decoupled components operating around a single state schema:

1. **The LLM Meta-Builder**: An orchestration engine that takes natural language user requests and compiles them into a validated structured schema representing the voice agent.  
2. **The FastAPI Web Service**: The backend engine exposing REST endpoints for the frontend chat, initiating outbound voice calls, and handling webhooks from the voice provider (Vapi/Retell).  
3. **The Interactive Dual-Pane UI**: A Streamlit application rendering the developer workspace, consisting of a real-time conversational chat on the left and a live JSON/state visualization on the right.

\+------------------------------------------------------------+  
|                        Streamlit UI                        |  
|  \+--------------------------+  \+------------------------+  |  
|  |   Left: Builder Chat     |  |  Right: Schema Preview |  |  
|  |   and Call Controls       |  |  and Real-time Logs    |  |  
|  \+-------------+------------+  \+-----------^------------+  |  
\+----------------|---------------------------|---------------+  
                 | (REST API)                | (State Sync)  
                 v                           |  
\+--------------------------------------------|---------------+  
|                        FastAPI Backend     |               |  
|  \+--------------------------+  \+-----------+------------+  |  
|  |  /api/builder/chat       |  |  SQLite State Store    |  |  
|  \+--------------------------+  \+------------------------+  |  
|  |  /api/voice/generate-web-token |                        |  
|  \+--------------------------+                              |  
|  |  /api/webhook/vapi       |                              |  
|  \+--------------------------+                              |  
\+----------------|-------------------------------------------+  
                 | (Outbound HTTPS Calls / Inbound Webhooks)  
                 v  
\+------------------------------------------------------------+  
|                     Voice Provider API                     |  
|                  (Vapi.ai / Retell AI)                     |  
\+------------------------------------------------------------+

## **2\. Core Schema Definition (Pydantic / Unified Spec)**

The absolute single source of truth for any generated agent is the VoiceAgentSpec model. It defines the identity, behavioral context, dynamic qualifying rules, and tool integration parameters.

\# File path suggestion: app/schemas.py  
from pydantic import BaseModel, Field  
from typing import List, Literal, Optional

class QualificationCriteria(BaseModel):  
    question: str \= Field(  
        ...,   
        description="The specific qualification question the voice agent must ask the lead (e.g., 'What is your monthly budget?')"  
    )  
    expected\_criteria: str \= Field(  
        ...,   
        description="The qualification validation rules (e.g., 'Budget must be at least $5,000 to qualify')"  
    )

class BookingToolConfig(BaseModel):  
    provider: Literal\["calendly", "hubspot", "custom"\] \= Field(  
        default="calendly",  
        description="The booking platform or webhook used by the voice agent"  
    )  
    booking\_url: str \= Field(  
        ...,   
        description="The actual target link or endpoint used to book the meeting"  
    )

class VoiceAgentSpec(BaseModel):  
    agent\_id: str \= Field(  
        ...,   
        description="A unique UUID string identifying this generated agent"  
    )  
    agent\_name: str \= Field(  
        ...,   
        description="The public-facing name of the voice agent (e.g., 'Sarah')"  
    )  
    company\_name: str \= Field(  
        ...,   
        description="The name of the company or business the agent represents"  
    )  
    business\_context: str \= Field(  
        ...,   
        description="Detailed background about the product, service, or target audience"  
    )  
    agent\_goal: str \= Field(  
        ...,   
        description="The clear target outcome of the phone call (e.g., 'Qualify and book a demo')"  
    )  
    tone: Literal\["professional", "friendly", "energetic", "empathetic"\] \= Field(  
        default="professional",  
        description="The communication tone the voice agent will adopt"  
    )  
    qualification\_pipeline: List\[QualificationCriteria\] \= Field(  
        default=\[\],   
        description="An ordered list of qualification questions to evaluate the lead"  
    )  
    booking\_config: Optional\[BookingToolConfig\] \= Field(  
        None,   
        description="The tool configurations for setting up calendar invites. If null, scheduling is bypassed."  
    )

## **3\. Web Service & API Contracts (FastAPI Endpoints)**

The backend web service must expose three critical interfaces.

### **3.1. Builder Chat Endpoint**

* **Path**: POST /api/builder/chat  
* **Purpose**: Receives user natural language instructions, maintains chat context, runs LLM structured extraction, updates the agent schema, and returns the response.  
* **Payload**:  
  {  
    "session\_id": "session-1234",  
    "user\_message": "Change the agent's name to David and make the budget threshold $10,000.",  
    "current\_spec": { ... } // Null on first call, passed back to maintain state  
  }

* **Response**:  
  {  
    "chat\_reply": "I have updated the agent's name to David and revised the budget question threshold to $10,000.",  
    "updated\_spec": {  
      "agent\_id": "agent-abcd",  
      "agent\_name": "David",  
      ...  
    }  
  }

### **3.2. Voice Outbound Initiation**

* **Path**: POST /api/voice/generate-web-token  
* **Purpose**: Compiles the current VoiceAgentSpec into a browser-call bootstrap payload and returns the Vapi Web SDK token for the Streamlit widget.  
* **Payload**:  
  {  
    "agent\_id": "agent-abcd",  
    "phone\_number": "+1234567890",  
    "spec": { ... }  
  }

* **Response**:  
  {  
    "status": "initiated",  
    "call\_id": "call-vapi-9876",  
    "message": "Outbound call successfully dispatched."  
  }

### **3.3. Vapi Integration Webhook**

* **Path**: POST /api/webhook/vapi  
* **Purpose**: Handles asynchronous callback events sent by Vapi, such as tool calls (e.g., booking a meeting) or call completions with call results.  
* **Payload Structure (Incoming from Vapi)**:  
  {  
    "message": {  
      "type": "tool-calls" | "end-of-call-report",  
      "call": {  
        "id": "call-vapi-9876",  
        "customer": { "number": "+1234567890" }  
      },  
      "toolCalls": \[  
        {  
          "name": "book\_meeting",  
          "args": {  
            "lead\_name": "John Doe",  
            "lead\_email": "john@example.com",  
            "selected\_time": "Friday at 3 PM"  
          }  
        }  
      \]  
    }  
  }

* **Response**: Returns a JSON acknowledging receipt or executing simulated actions, matching Vapi's webhook response structure.

## **4\. Voice Prompt Compilation Architecture**

The system compiles the VoiceAgentSpec model into a structured System Prompt for the voice platform. The generator function must execute deterministic rules:

\# File path suggestion: app/builder.py

def compile\_vapi\_prompt(spec: VoiceAgentSpec) \-\> str:  
    """  
    Translates the validated agent specification into a robust, high-performance  
    conversational system prompt for the voice execution layer.  
    """  
    \# 1\. Compile qualification questions list  
    questions\_block \= ""  
    for idx, q in enumerate(spec.qualification\_pipeline, 1):  
        questions\_block \+= f"{idx}. Question: \\"{q.question}\\"\\n   Criteria to qualify: {q.expected\_criteria}\\n"  
          
    \# 2\. Define the structured flow instructions  
    prompt \= f"""You are {spec.agent\_name}, a highly skilled conversational AI voice assistant.  
You are calling on behalf of the company '{spec.company\_name}'.

\#\# Business Context & Product Description:  
{spec.business\_context}

\#\# Your Absolute Objective:  
{spec.agent\_goal}

\#\# Tone & Personality constraints:  
Maintain a {spec.tone} tone. Speak in short, conversational sentences. Never read out large walls of text. Be empathetic, polite, and brief.

\#\# Core Conversation Flow:  
1\. Greet the recipient, introduce yourself as {spec.agent\_name} from {spec.company\_name}, and explain the purpose of your call.  
2\. Ask the following qualification questions one by one. NEVER ask more than one question at a time. Wait for the customer's response and validate it against the given criteria before proceeding.

{questions\_block}

3\. If the lead is qualified, trigger the 'book\_meeting' tool to secure a session on our calendar.  
4\. If the lead is unqualified, politely explain that our services are not the ideal fit at this time, thank them for their time, and conclude the call gracefully.  
"""  
    return prompt

## **5\. Webhook & Mock-Suite Architecture (Simulation Mode)**

To satisfy the non-negotiable simulation principle from constitution.md, the platform provides a test interface:

1. **Local Simulator Hook**: A utility that receives a textual prompt simulating user utterances during a mock phone call.  
2. **Tool-Call Mock Test**: An API testing endpoint that takes a mocked JSON representation of a Vapi callback and triggers the mock CRM updates, validating the server's database state without any actual VoIP latency.

## **6\. Interactive Dual-Pane UI Specification**

The Streamlit UI is structured as follows:

\+---------------------------------------------------------------------------------+  
|                                 ALTA HQ AI BUILDER                              |  
\+---------------------------------------------------------------------------------+  
|                                                                                 |  
|  \[LEFT PANE: CONVERSATIONAL BUILDER\]      \[RIGHT PANE: CONFIGURATION & LOGS\]    |  
|                                                                                 |  
|  \+-------------------------------------+  \+----------------------------------+  |  
|  | \[Chat Interface\]                    |  | \[Agent Spec Preview\]             |  |  
|  |                                     |  | {                                |  |  
|  | Bot: Hi\! Tell me about your voice   |  |   "agent\_name": "Sarah",         |  |  
|  |      agent's goals.                 |  |   "company\_name": "SaaS Corp",   |  |  
|  |                                     |  |   "qualification\_pipeline": \[...\]|  |  
|  | User: Make her a recruiter named    |  | }                                |  |  
|  |       Amy who asks for coding exp.  |  \+----------------------------------+  |  
|  |                                     |  | \[Browser Call Center\]           |  |  
|  | \[Input Message...             \]     |  | Click Start Web Call in Streamlit  |  
|  \+-------------------------------------+  | \[Start Web Call\]     |  |  
|                                           \+----------------------------------+  |  
|                                           | \[Real-time Webhook Call Logs\]    |  |  
|                                           | \> Call started...                |  |  
|                                           | \> Tool 'book\_meeting' triggered\! |  |  
|                                           | \> \[CRM\] Lead Synced to HubSpot.  |  |  
|                                           \+----------------------------------+  |  
\+---------------------------------------------------------------------------------+

## **7\. Quality Gates & Non-Functional Requirements**

1. **Structured Outputs**: All communications with LLMs within api/builder/chat must enforce structural response formats to avoid JSON serialization failures in the UI.  
2. **Deterministic Fallbacks**: If the connection to Vapi fails, the UI must intercept the error and seamlessly transition to a conversational chat-based simulator of the voice agent.  
3. **Traceability**: Every mutation of the schema triggers a unique revision id saved in SQLite, allowing the user to undo or trace changes.