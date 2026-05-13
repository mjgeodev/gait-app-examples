#!/usr/bin/env python
"""
Agent Handoff via Tool Functions (MAO pattern)

Demonstrates the MAO handoff pattern where agents transfer control
by returning Agent objects from tool functions. Unlike SupervisorLLM
routing (40_agency_routing.py), here agents self-route by deciding
when to hand off to another agent.

A customer support pipeline:
- Triage agent classifies the issue and hands off to a specialist
- Billing agent handles payment/invoice questions with a lookup tool
- Technical agent handles outage/error reports with a status check tool
- Specialists can hand back to triage if the topic changes

Usage:
    python 43_agency_handoff_tools.py
"""
import os
from datetime import datetime

from gait import Agent, MAO, ObserverLoguru

model = "azure/gpt-4.1"


# --- Tool functions for specialist agents ---

def lookup_invoice(invoice_id: str) -> str:
    """Look up an invoice by its ID and return the details.

    :param invoice_id: The invoice identifier (e.g. INV-001).
    :return: Invoice details including amount, date, and status.
    """
    invoices = {
        "INV-001": {"amount": 150.00, "date": "2026-01-15", "status": "paid"},
        "INV-002": {"amount": 320.50, "date": "2026-02-20", "status": "overdue"},
        "INV-003": {"amount": 89.99, "date": "2026-03-01", "status": "pending"},
    }
    inv = invoices.get(invoice_id.upper())
    if inv:
        return f"Invoice {invoice_id}: ${inv['amount']:.2f}, dated {inv['date']}, status: {inv['status']}"
    return f"Invoice {invoice_id} not found. Available: INV-001, INV-002, INV-003."


def check_system_status(service_name: str) -> str:
    """Check the operational status of a service.

    :param service_name: The name of the service to check (e.g. api, database, web).
    :return: Current status and uptime information.
    """
    services = {
        "api": {"status": "degraded", "uptime": "99.2%", "note": "Intermittent 503 errors since 14:00 UTC"},
        "database": {"status": "operational", "uptime": "99.99%", "note": "All systems normal"},
        "web": {"status": "operational", "uptime": "99.95%", "note": "All systems normal"},
    }
    svc = services.get(service_name.lower())
    if svc:
        return f"{service_name}: {svc['status']} (uptime: {svc['uptime']}). {svc['note']}"
    return f"Unknown service '{service_name}'. Available: api, database, web."


# --- Build agents (forward-declared for cross-referencing) ---

# Placeholders for handoff functions — defined after agents are created
billing_agent = None
technical_agent = None
triage_agent = None


def transfer_to_billing() -> Agent:
    """Transfer to the billing agent for payment, invoice, or account questions.

    :return: The billing specialist agent.
    """
    return billing_agent


def transfer_to_technical() -> Agent:
    """Transfer to the technical agent for outage, error, or system status questions.

    :return: The technical specialist agent.
    """
    return technical_agent


def transfer_to_triage() -> Agent:
    """Transfer back to triage when the user changes topic or needs a different specialist.

    :return: The triage agent.
    """
    return triage_agent


# --- Create agents ---

triage_agent = Agent(
    model=model,
    name="triage",
    description="Routes customer issues to the right specialist.",
    instructions=(
        "You are the triage agent for customer support. "
        "Analyze the user's message and transfer to the appropriate specialist:\n"
        "- Billing questions (invoices, payments, charges) → transfer_to_billing\n"
        "- Technical issues (errors, outages, system status) → transfer_to_technical\n"
        "Do NOT answer the question yourself — always transfer to a specialist."
    ),
    functions=[transfer_to_billing, transfer_to_technical],
    temperature=0.0,
)

billing_agent = Agent(
    model=model,
    name="billing",
    description="Handles payment, invoice, and account billing questions.",
    instructions=(
        "You are the billing specialist. Help users with invoice lookups, "
        "payment questions, and account charges. Use the lookup_invoice tool "
        "when the user asks about a specific invoice. "
        "If the user changes topic to a technical issue, transfer back to triage."
    ),
    functions=[lookup_invoice, transfer_to_triage],
    temperature=0.0,
)

technical_agent = Agent(
    model=model,
    name="technical",
    description="Handles outage reports, error troubleshooting, and system status checks.",
    instructions=(
        "You are the technical support specialist. Help users with system "
        "status checks, error reports, and outage information. Use the "
        "check_system_status tool to look up service status. "
        "If the user changes topic to a billing question, transfer back to triage."
    ),
    functions=[check_system_status, transfer_to_triage],
    temperature=0.0,
)


def main():
    mao = MAO(triage_agent, observer=ObserverLoguru())

    print("=" * 60)
    print("Customer Support - Agent Handoff Demo")
    print("=" * 60)

    # Example 1: Billing question — triage → billing (with tool use)
    print("\n[Example 1: Billing question]")
    print("User: What's the status of invoice INV-002?")
    print("-" * 60)
    for response in mao("What's the status of invoice INV-002?"):
        if response.content:
            print(f"[{response.agent.name}]: {response.content}")
            mao.terminate()

    # Example 2: Follow-up stays with billing
    print("\n[Example 2: Follow-up - should stay with billing]")
    print("User: And INV-003?")
    print("-" * 60)
    for response in mao("And INV-003?"):
        if response.content:
            print(f"[{response.agent.name}]: {response.content}")
            mao.terminate()

    # Example 3: Topic change — billing → triage → technical
    print("\n[Example 3: Topic change - billing → triage → technical]")
    print("User: Actually, I'm getting 503 errors on the API. What's going on?")
    print("-" * 60)
    for response in mao("Actually, I'm getting 503 errors on the API. What's going on?"):
        if response.content:
            print(f"[{response.agent.name}]: {response.content}")
            mao.terminate()

    print("\n" + "=" * 60)
    print("Demo complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()
