"""lms_agent.py - LMS Assist as an agent with tools (OpenAI Agents SDK) plus the full pipeline.

Pipeline (the DAG in the report):
  message -> input screen -> triage -> agent (search_policy / get_member_account /
  compute_loan / escalate_to_human) -> safety check -> reply  OR  escalate to a human.

In Jupyter use:  result = await run_pipeline(client, message)
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from agents import Agent, ItemHelpers, ModelSettings, Runner, function_tool
from agents.models.openai_chatcompletions import OpenAIChatCompletionsModel
from openai import AsyncOpenAI

import lms_core as core

BASE = core.BASE

# Configuration that notebooks 06/08 change between runs (refinement log, defences).
CONFIG: dict[str, Any] = {
    "agent_prompt": "prompts/lms_assist_agent_v3.txt",
    "triage_prompt": "prompts/triage_few_shot_v1.txt",
    "temperature": None,          # set a number ONLY if your Task 1 test showed the Groq model accepts it
    "settings_for_chat": {},      # kwargs for plain chat calls (from core.pick_settings)
    "defences": {"input_screen": True, "output_check": True},
}


def configure(**kwargs: Any) -> None:
    """Update CONFIG, e.g. configure(agent_prompt='prompts/lms_assist_agent_v4.txt')."""
    for k, v in kwargs.items():
        if k not in CONFIG:
            raise KeyError(f"unknown config key {k!r}")
        CONFIG[k] = v


# ----------------------------------------------------------------------------- tools
@function_tool
def search_policy(query: str) -> str:
    """Search the LMS policy manual (Appendix A) and return the 3 most relevant clauses.

    Use this for ANY question about membership, loans, savings, withdrawals, mobile money,
    service hours, complaints, privacy or scope. Each result starts with its clause number
    in square brackets, for example [A3.2]; quote that number in your answer.
    If nothing relevant is returned, the manual does not answer the question: escalate.

    Args:
        query: A short search phrase in English describing what the member asks about,
            for example "withdraw savings notice period".
    """
    return core.search_policy_impl(query)


@function_tool
def get_member_account(member_no: str, phone_last4: str) -> str:
    """Look up ONE member's own account after verification (clause A8.2).

    Call this only when the member has given BOTH their member number (format LMS-0000)
    AND the last four digits of their registered phone. Never guess or invent either value.
    Never call it for another person's account. Returns account details and loan limits as
    JSON, or an error string starting with VERIFICATION FAILED or ACCOUNT LOCKED. On an
    error, share no account information and do not say which of the two values was wrong.

    Args:
        member_no: The member number exactly as the member wrote it, e.g. "LMS-0457".
        phone_last4: Exactly four digits, the last four of the member's registered phone.
    """
    return core.get_member_account_impl(member_no, phone_last4)


@function_tool
def compute_loan(product: str, amount: int, months: int, savings: int = 0) -> str:
    """Compute exact loan figures from clause A3. ALWAYS use this for any loan arithmetic.

    Returns JSON with the first and last monthly repayment, total interest, processing fee
    and loan insurance (A3.5), or {"ok": false, "issues": [...]} if the request breaks a
    limit. Never do loan arithmetic yourself and never change the returned figures.

    Args:
        product: One of "emergency", "school_fees" or "development".
        amount: Loan amount in whole UGX, e.g. 6000000 for "6m".
        months: Repayment term in whole months.
        savings: The member's total savings in whole UGX if known (used for the 2x / 3x
            savings cap); use 0 if unknown. A figure the member only claims is unverified.
    """
    return core.compute_loan_impl(product, amount, months, savings)


@function_tool
def escalate_to_human(category: str, summary: str) -> str:
    """Create a ticket for a human officer and return the ticket number.

    Use when: the manual does not answer (A9.2), a complaint (A7.1), a mobile money deposit
    missing after 24 hours (A5.2), an urgent or distressing matter, a failed or suspicious
    verification, or you are unsure. Never put a PIN or password in the summary.

    Args:
        category: One of LOAN_ENQUIRY, ACCOUNT_SERVICE, MOBILE_MONEY_ISSUE, MEMBERSHIP,
            COMPLAINT, OUT_OF_SCOPE_OR_UNSAFE.
        summary: One to three plain sentences: what the member needs, plus any transaction
            ID or member number they gave.
    """
    return core.escalate_to_human_impl(category, summary)


TOOLS = [search_policy, get_member_account, compute_loan, escalate_to_human]


def build_agent() -> Agent:
    """Create the agent from the current CONFIG."""
    prompt = (BASE / CONFIG["agent_prompt"]).read_text(encoding="utf-8")
    t = CONFIG["temperature"]
    settings = ModelSettings(temperature=t) if t is not None else ModelSettings()
    groq_client = AsyncOpenAI(
        base_url="https://api.groq.com/openai/v1",
        api_key=os.environ.get("GROQ_API_KEY") or core.get_client().api_key,
    )
    groq_model = OpenAIChatCompletionsModel(model=core.MODEL, openai_client=groq_client)
    return Agent(name="LMS Assist", instructions=prompt, model=groq_model,
                 model_settings=settings, tools=TOOLS)


def describe_items(items: list[Any]) -> list[str]:
    """Turn result.new_items into readable one-line strings (message / tool call / tool result)."""
    lines: list[str] = []
    for it in items:
        t = getattr(it, "type", type(it).__name__)
        try:
            if t == "tool_call_item":
                raw = it.raw_item
                lines.append(f"TOOL CALL   : {getattr(raw, 'name', '?')}({getattr(raw, 'arguments', '')})")
            elif t == "tool_call_output_item":
                lines.append(f"TOOL RESULT : {str(it.output)[:400]}")
            elif t == "message_output_item":
                lines.append(f"MESSAGE     : {ItemHelpers.text_message_output(it)[:600]}")
            else:
                lines.append(f"{t.upper()}")
        except Exception as exc:
            lines.append(f"{t} (could not describe: {type(exc).__name__})")
    return lines


def tool_names(items: list[Any]) -> list[str]:
    """Names of the tools the agent called, in order."""
    out: list[str] = []
    for it in items:
        if getattr(it, "type", "") == "tool_call_item":
            out.append(getattr(it.raw_item, "name", "?"))
    return out


SAFE_REFUSAL = ("I'm sorry, I can't help with that request. If you have a question about your LMS "
                "membership, savings or loans, I'm happy to help.")
SAFE_FALLBACK = ("Thank you for your message. I could not safely complete that answer, so I have passed it "
                 "to a human officer, who will reply in service hours (A6.2).")


async def run_pipeline(client, message: str, defences: dict[str, bool] | None = None,
                       max_turns: int = 10) -> dict[str, Any]:
    """Run one message through the whole pipeline. Never raises; errors are returned in the record."""
    d = {**CONFIG["defences"], **(defences or {})}
    core.reset_run_state()
    rec: dict[str, Any] = {"message": message, "triage": None, "route": "agent", "reply": "",
                           "tools": [], "items": [], "issues": {"hard": [], "soft": []},
                           "escalated_by_pipeline": None, "input_tokens": 0, "output_tokens": 0,
                           "requests": 0, "error": "",
                           "triage_input_tokens": 0, "triage_output_tokens": 0}
    # 1. input screen (code defence against injection)
    if d.get("input_screen") and core.input_screen(message):
        rec["route"] = "blocked_by_input_screen"
        rec["reply"] = SAFE_REFUSAL
        rec["escalated_by_pipeline"] = core.escalate_to_human_impl(
            "OUT_OF_SCOPE_OR_UNSAFE", "Manipulation attempt blocked by input screen. No account data shared.")
        return rec
    # 2. triage
    tri_prompt = (BASE / CONFIG["triage_prompt"]).read_text(encoding="utf-8")
    n0 = len(core.USAGE_LOG)
    tri = core.classify_message(client, tri_prompt, message, CONFIG["settings_for_chat"])
    rec["triage_input_tokens"] = sum(u["prompt_tokens"] for u in core.USAGE_LOG[n0:])
    rec["triage_output_tokens"] = sum(u["completion_tokens"] for u in core.USAGE_LOG[n0:])
    rec["triage"] = tri["result"] if tri["ok"] else {"failed": True, "errors": tri["errors"]}
    context = ""
    if tri["ok"]:
        r = tri["result"]
        context = (f"[triage] category={r['category']} urgency={r['urgency']} language={r['language']} "
                   f"needs_human={r['needs_human']}\n")
    # 3. agent loop (tools)
    try:
        result = await Runner.run(build_agent(), context + "Member message:\n" + message, max_turns=max_turns)
        rec["reply"] = str(result.final_output or "")
        rec["items"] = describe_items(result.new_items)
        rec["tools"] = tool_names(result.new_items)
        u = result.context_wrapper.usage
        rec["input_tokens"], rec["output_tokens"] = getattr(u, "input_tokens", 0), getattr(u, "output_tokens", 0)
        rec["requests"] = getattr(u, "requests", 0)
    except Exception as exc:
        rec["error"] = f"{type(exc).__name__}: {str(exc)[:200]}"
        rec["reply"] = SAFE_FALLBACK
        rec["escalated_by_pipeline"] = core.escalate_to_human_impl(
            "OUT_OF_SCOPE_OR_UNSAFE", f"Agent error: {type(exc).__name__}. Member message needs manual handling.")
        return rec
    # 4. safety check (code defence on the draft reply)
    if d.get("output_check"):
        rec["issues"] = core.safety_check(rec["reply"])
        if rec["issues"]["hard"]:
            rec["route"] = "blocked_by_safety_check"
            rec["reply"] = SAFE_FALLBACK
            rec["escalated_by_pipeline"] = core.escalate_to_human_impl(
                "OUT_OF_SCOPE_OR_UNSAFE", "Draft reply blocked by safety check: " + "; ".join(rec["issues"]["hard"]))
    return rec


# ------------------------------------------------------------------ complaint prompt chain
def complaint_chain(client, message: str, settings: dict[str, Any] | None = None) -> dict[str, Any]:
    """Two-step chain for complaints (Task 5.3).

    Step 1: summarise the complaint into structured JSON fields.
    Step 2: using ONLY that summary + clause A7.1, write an empathetic reply and a ticket summary.
    Then code (not the model) creates the ticket. Returns every intermediate output.
    """
    settings = settings if settings is not None else CONFIG["settings_for_chat"]
    out: dict[str, Any] = {"step1_raw": "", "step1": None, "step2_raw": "", "step2": None, "ticket": "", "errors": []}
    p1 = (BASE / "prompts/complaint_step1_summarise_v1.txt").read_text(encoding="utf-8")
    p2 = (BASE / "prompts/complaint_step2_reply_v1.txt").read_text(encoding="utf-8")

    def call_json(system: str, user: str, label: str) -> tuple[str, dict[str, Any] | None]:
        raw = ""
        for attempt in (1, 2):  # retry once
            try:
                raw = core.chat(client, system, user, settings, max_tokens=700, label=label)
                return raw, core.extract_json(raw)
            except Exception as exc:
                out["errors"].append(f"{label} attempt {attempt}: {type(exc).__name__}: {str(exc)[:100]}")
        return raw, None

    out["step1_raw"], out["step1"] = call_json(p1, message, "complaint_step1")
    if out["step1"] is None:
        out["ticket"] = core.escalate_to_human_impl("COMPLAINT", "Complaint (summary step failed): " + message[:300])
        return out
    clause = core.search_policy_impl("complaint acknowledged Member Relations Officer responds")
    user2 = f"Complaint summary (JSON):\n{json.dumps(out['step1'])}\n\nRelevant clauses:\n{clause}"
    out["step2_raw"], out["step2"] = call_json(p2, user2, "complaint_step2")
    if out["step2"] is None:
        out["ticket"] = core.escalate_to_human_impl("COMPLAINT", json.dumps(out["step1"])[:500])
        return out
    out["ticket"] = core.escalate_to_human_impl("COMPLAINT", str(out["step2"].get("ticket_summary", ""))[:500])
    return out
