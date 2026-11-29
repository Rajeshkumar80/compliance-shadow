"""Agent graph assembly and pipeline entry point.

``build_agent_graph`` compiles the LangGraph ``StateGraph`` wiring the six
agents in a linear flow, with the Independent Verifier running last over
all accumulated findings:

    regulation -> repository_analysis -> policy_applicability -> impact
        -> remediation -> verifier

``run_agent_pipeline`` compiles (once, cached) and invokes the graph. With
no ``LLM_API_KEY`` the LLM gateway returns deterministic schema-valid
mocks, so the pipeline still produces evidence-backed findings end to end.
"""

from __future__ import annotations

from typing import Any, Optional

from langgraph.graph import END, START, StateGraph

from app.agents.impact import impact_node
from app.agents.llm_gateway import LiteLLMClient
from app.agents.policy_applicability import policy_applicability_node
from app.agents.regulation import regulation_node
from app.agents.remediation import remediation_node
from app.agents.repository_analysis import repository_analysis_node
from app.agents.state import AgentState
from app.agents.tools import assert_tool_safety, build_tool_allowlists
from app.agents.tracing import Tracer
from app.agents.verifier import verifier_node
from app.config import Settings, get_settings
from app.repository.repository import Repository


def build_agent_graph(
    repository: Optional[Repository] = None,
    settings: Optional[Settings] = None,
    gateway: Optional[LiteLLMClient] = None,
    tracer: Optional[Tracer] = None,
    github_scan_client: Any = None,
):
    """Compile the agent StateGraph.

    ``github_scan_client`` lets callers pin a read-only (offline) GitHub
    client for the repo scan; when omitted the default client is used and
    falls back to the seeded inventory when GitHub is unreachable.
    """
    settings = settings or get_settings()
    gateway = gateway or LiteLLMClient(settings=settings)
    tracer = tracer or Tracer(settings=settings)

    allowlists = build_tool_allowlists(
        repository=repository,
        settings=settings,
        github_scan_client=github_scan_client,
    )
    assert_tool_safety(allowlists)

    graph = StateGraph(AgentState)

    graph.add_node(
        "regulation",
        regulation_node(gateway, tracer, allowlists["regulation"], repository),
    )
    graph.add_node(
        "repository_analysis",
        repository_analysis_node(allowlists["repository_analysis"]),
    )
    graph.add_node(
        "policy_applicability",
        policy_applicability_node(
            gateway, tracer, allowlists["policy_applicability"], repository
        ),
    )
    graph.add_node(
        "impact",
        impact_node(gateway, tracer, allowlists["impact"], repository),
    )
    graph.add_node(
        "remediation",
        remediation_node(gateway, tracer, allowlists["remediation"], repository),
    )
    graph.add_node(
        "verifier",
        verifier_node(allowlists["verifier"], repository),
    )

    graph.add_edge(START, "regulation")
    graph.add_edge("regulation", "repository_analysis")
    graph.add_edge("repository_analysis", "policy_applicability")
    graph.add_edge("policy_applicability", "impact")
    graph.add_edge("impact", "remediation")
    graph.add_edge("remediation", "verifier")
    graph.add_edge("verifier", END)

    return graph.compile()


def run_agent_pipeline(
    input_state: dict[str, Any],
    repository: Optional[Repository] = None,
    settings: Optional[Settings] = None,
    gateway: Optional[LiteLLMClient] = None,
    tracer: Optional[Tracer] = None,
    github_scan_client: Any = None,
) -> dict[str, Any]:
    """Run the full agent pipeline and return the verified result.

    Input state keys (see :class:`~app.agents.state.AgentState`):
    ``organisation_id``, ``jurisdiction``, ``policy_profile``,
    ``candidate_change`` (dict with title/description/source_url/
    document_version/effective_date/clauses), ``repo_url``.

    Returns a dict with ``regulation_proposal``, ``repo_analysis``,
    ``applicability``, ``verified_findings``, ``flagged_findings``,
    ``remediation_proposals``, ``verifier_verdict`` and
    ``human_review_required``.
    """
    settings = settings or get_settings()

    compiled = build_agent_graph(
        repository=repository,
        settings=settings,
        gateway=gateway,
        tracer=tracer,
        github_scan_client=github_scan_client,
    )

    final_state: dict[str, Any] = dict(input_state)
    final_state.setdefault("raw_findings", [])
    final_state = compiled.invoke(final_state)

    return {
        "regulation_proposal": final_state.get("regulation_proposal"),
        "repo_analysis": final_state.get("repo_analysis"),
        "applicability": final_state.get("applicability"),
        "verified_findings": final_state.get("verified_findings", []),
        "flagged_findings": final_state.get("flagged_findings", []),
        "remediation_proposals": final_state.get("remediation_proposals", []),
        "verifier_verdict": final_state.get("verifier_verdict"),
        "human_review_required": final_state.get("human_review_required", True),
    }
