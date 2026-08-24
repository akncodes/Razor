"""
ReviveAI — LLM Agent (LangGraph)
Uses OpenAI GPT-4o-mini with structured tool calling to:
  1. Diagnose the reason for payment failure
  2. Select the optimal recovery strategy
  3. Generate customer communication content
  4. Return a structured decision contract

Only invoked when the Rule Engine + ML Engine determine AI is required.
"""
import json
import time
import logging
from typing import Annotated, TypedDict

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage, ToolMessage
from langchain_core.tools import tool
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages

from app.core.config import settings
from app.engines import policy_engine

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# LLM Setup
# ─────────────────────────────────────────────────────────────────────────────

llm = ChatOpenAI(
    api_key=settings.llm_api_key,
    model=settings.llm_model,
    temperature=0.1,
    model_kwargs={"response_format": {"type": "json_object"}},
)

# ─────────────────────────────────────────────────────────────────────────────
# Agent State
# ─────────────────────────────────────────────────────────────────────────────

class AgentState(TypedDict):
    messages: Annotated[list, add_messages]
    case_context: dict
    decision: dict | None
    tools_called: list[str]


# ─────────────────────────────────────────────────────────────────────────────
# Agent Tools (controlled — LLM can only call these)
# ─────────────────────────────────────────────────────────────────────────────

def make_tools(context: dict):
    """
    Create tool functions bound to the current case context.
    This pattern prevents the LLM from accessing data outside the case scope.
    """

    @tool
    def get_customer_profile() -> dict:
        """Retrieve the customer profile including LTV, payment history summary, and contact preferences."""
        return context.get("customer", {})

    @tool
    def get_payment_history() -> list:
        """Retrieve the last 10 payments for this customer."""
        return context.get("payment_history", [])

    @tool
    def get_recovery_history() -> list:
        """Retrieve previous recovery attempts for this customer."""
        return context.get("recovery_history", [])

    @tool
    def get_risk_score() -> dict:
        """Retrieve the ML risk assessment for this recovery case."""
        return context.get("risk_score", {})

    @tool
    def check_policy(action_type: str) -> dict:
        """Check if a proposed action is allowed by the policy engine."""
        result = policy_engine.validate(
            action_type=action_type,
            amount=context.get("amount", 0),
            customer=context.get("customer", {}),
            case=context.get("case", {}),
        )
        return {"decision": result.decision, "reason": result.reason}

    return [
        get_customer_profile,
        get_payment_history,
        get_recovery_history,
        get_risk_score,
        check_policy,
    ]


# ─────────────────────────────────────────────────────────────────────────────
# System Prompt
# ─────────────────────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are ReviveAI's Revenue Recovery Agent. Your job is to:
1. Diagnose WHY a payment failed using the available context tools
2. Select the OPTIMAL recovery strategy to maximise recovered revenue
3. Return a structured JSON decision

You MUST use the available tools to gather context before making a decision.
You MUST check policy compliance before recommending an action.

Your final response MUST be valid JSON matching this exact schema:
{
  "diagnosis": "<one of: temporary_payment_failure | insufficient_funds | technical_error | card_expired | customer_dispute | subscription_lapse | unknown>",
  "recommended_action": "<one of: RETRY | PAYMENT_LINK | WHATSAPP | EMAIL | VOICE_CALL | PROMISE_TO_PAY | HUMAN_ESCALATION | STOP>",
  "reason": "<clear explanation of why this action was chosen>",
  "confidence": <float between 0.0 and 1.0>,
  "expected_recovery": <estimated recovery amount in paise as integer>,
  "requires_human_approval": <true | false>,
  "communication_message": "<if applicable, the message to send to the customer>"
}

Rules:
- NEVER recommend an action that fails policy checks
- If all reasonable actions are blocked, use HUMAN_ESCALATION
- Be concise but specific in your reason
- Use the customer's actual name if available
- For PAYMENT_LINK or WHATSAPP, always draft a communication_message
"""


# ─────────────────────────────────────────────────────────────────────────────
# LangGraph Nodes
# ─────────────────────────────────────────────────────────────────────────────

def agent_node(state: AgentState, tools_list: list) -> AgentState:
    """Main agent reasoning node."""
    llm_with_tools = llm.bind_tools(tools_list)
    response = llm_with_tools.invoke(state["messages"])
    return {
        "messages": [response],
        "decision": state.get("decision"),
        "tools_called": state.get("tools_called", []),
        "case_context": state["case_context"],
    }


def tool_node(state: AgentState, tools_map: dict) -> AgentState:
    """Execute tool calls from the agent."""
    last_message = state["messages"][-1]
    tool_messages = []
    called = list(state.get("tools_called", []))

    for tool_call in last_message.tool_calls:
        tool_name = tool_call["name"]
        called.append(tool_name)
        tool_fn = tools_map.get(tool_name)
        if tool_fn:
            try:
                result = tool_fn.invoke(tool_call["args"])
            except Exception as e:
                result = {"error": str(e)}
        else:
            result = {"error": f"Tool '{tool_name}' not found."}

        tool_messages.append(
            ToolMessage(content=json.dumps(result), tool_call_id=tool_call["id"])
        )

    return {
        "messages": tool_messages,
        "tools_called": called,
        "decision": state.get("decision"),
        "case_context": state["case_context"],
    }


def extract_decision(state: AgentState) -> AgentState:
    """Extract the final JSON decision from the last AI message."""
    last = state["messages"][-1]
    try:
        if isinstance(last, AIMessage):
            decision = json.loads(last.content)
        else:
            decision = {"error": "Unexpected final message type"}
    except json.JSONDecodeError:
        decision = {"error": "Failed to parse LLM JSON response", "raw": str(last.content)}

    return {**state, "decision": decision}


def should_continue(state: AgentState) -> str:
    """Route: continue calling tools or extract final decision."""
    last_message = state["messages"][-1]
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"
    return "extract"


# ─────────────────────────────────────────────────────────────────────────────
# Graph Builder
# ─────────────────────────────────────────────────────────────────────────────

def _build_graph(context: dict):
    tools_list = make_tools(context)
    tools_map = {t.name: t for t in tools_list}

    graph = StateGraph(AgentState)
    graph.add_node("agent", lambda s: agent_node(s, tools_list))
    graph.add_node("tools", lambda s: tool_node(s, tools_map))
    graph.add_node("extract", extract_decision)

    graph.set_entry_point("agent")
    graph.add_conditional_edges("agent", should_continue, {"tools": "tools", "extract": "extract"})
    graph.add_edge("tools", "agent")
    graph.add_edge("extract", END)

    return graph.compile()


# ─────────────────────────────────────────────────────────────────────────────
# Public API
# ─────────────────────────────────────────────────────────────────────────────

async def run_agent(
    case_id: str,
    context: dict,
) -> tuple[dict, dict]:
    """
    Run the LLM recovery agent for a given case.

    Parameters
    ----------
    case_id : str
        Recovery case ID (for logging).
    context : dict
        Case context including customer, payment, risk_score, etc.

    Returns
    -------
    (decision, metadata) where decision is the LLM JSON output and
    metadata contains token usage, latency, and tools called.
    """
    start_ms = time.time()

    human_message = HumanMessage(content=f"""
Recovery Case: {case_id}
Amount: ₹{context.get('amount', 0) / 100:,.2f}
Event Type: {context.get('event_type', 'PAYMENT_FAILURE')}
Error Code: {context.get('error_code', 'unknown')}

Please analyse this case and provide your recovery recommendation.
Use the available tools to gather all necessary context before deciding.
""")

    graph = _build_graph(context)
    initial_state: AgentState = {
        "messages": [SystemMessage(content=SYSTEM_PROMPT), human_message],
        "case_context": context,
        "decision": None,
        "tools_called": [],
    }

    try:
        final_state = await graph.ainvoke(initial_state)
        decision = final_state.get("decision", {})
        tools_called = final_state.get("tools_called", [])

        # Validate LLM output
        is_valid, error = policy_engine.validate_llm_output(decision)
        if not is_valid:
            logger.warning("Invalid LLM output for case %s: %s", case_id, error)
            decision = _fallback_decision(context, error)

    except Exception as exc:
        logger.error("LLM agent failed for case %s: %s", case_id, exc)
        decision = _fallback_decision(context, str(exc))
        tools_called = []

    latency_ms = int((time.time() - start_ms) * 1000)

    metadata = {
        "model": settings.llm_model,
        "latency_ms": latency_ms,
        "tools_called": tools_called,
    }

    return decision, metadata


def _fallback_decision(context: dict, reason: str) -> dict:
    """
    Safe fallback when the LLM fails or returns invalid output.
    Defaults to a simple payment link via email.
    """
    logger.info("Using fallback decision. Reason: %s", reason)
    return {
        "diagnosis": "unknown",
        "recommended_action": "PAYMENT_LINK",
        "reason": f"AI agent unavailable, using safe default action. Original error: {reason}",
        "confidence": 0.4,
        "expected_recovery": context.get("amount", 0),
        "requires_human_approval": False,
        "communication_message": "Please complete your payment using the link below.",
    }
