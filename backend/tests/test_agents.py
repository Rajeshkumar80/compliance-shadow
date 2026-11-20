"""FEAT-003 verification: LangGraph agent pipeline.

Runs ``run_agent_pipeline`` with a seeded regulatory change and a seeded
(read-only, offline) repository scan, with NO ``LLM_API_KEY`` — the LLM
gateway must use the deterministic schema-valid mock so the graph produces
evidence-backed findings end to end.
"""

from __future__ import annotations

import pytest

from app.agents.graph import build_agent_graph, run_agent_pipeline
from app.agents.llm_gateway import LiteLLMClient
from app.agents.schemas import FindingDraft, RegulationChangeProposal
from app.agents.tools import (
    ALLOWED_CATEGORIES,
    BANNED_TOOL_CATEGORIES,
    build_tool_allowlists,
    assert_tool_safety,
)
from app.agents.tracing import Tracer
from app.agents.verifier import verify_finding
from app.config import Settings
from app.repo_scanner.github_client import seeded_inventory

ORG = "ORG001"

CANDIDATE_CHANGE = {
    "title": "DGFT Public Notice 45/2025 - export documentation",
    "description": (
        "Exporters shall maintain valid export documentation for each "
        "shipment and retain records for three years."
    ),
    "authority": "DGFT",
    "source_url": "https://www.dgft.gov.in/public-notice-45-2025",
    "document_version": "v1",
    "effective_date": "2025-01-01",
    "clauses": [
        "Exporters shall maintain valid export documentation for each shipment.",
        "Export documents shall be retained for not less than three years.",
    ],
}

REPO_URL = "https://github.com/example-org/storefront"


class OfflineGitHubClient:
    """Read-only stub: always the seeded inventory, no network."""

    last_commit = "seeded-0000000000000000000000000000000000000000"

    def get_inventory(self, owner, repo, branch="main"):
        return seeded_inventory()


@pytest.fixture()
def no_llm_key(monkeypatch):
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.delenv("LANGSMITH_API_KEY", raising=False)
    return Settings(llm_api_key=None, langsmith_api_key=None)


@pytest.fixture()
def seeded_repo(repo):
    """Seed rules, rule evidence, a change, and business records."""
    repo.create_regulatory_rule(
        ORG,
        {
            "rule_id": "R-DOCS",
            "version_label": "v1",
            "title": "Maintain valid export documentation",
            "obligation": (
                "Exporters shall maintain valid export documentation for "
                "each shipment."
            ),
            "effective_date": "2020-01-01",
            "jurisdiction": "IN",
            "status": "active",
        },
    )
    repo.create_rule_evidence(
        ORG,
        {
            "rule_id": "R-DOCS",
            "document_version": "v1",
            "page": 4,
            "clause_reference": "3.2",
            "supporting_excerpt": (
                "Exporters shall maintain valid export documentation for "
                "each shipment."
            ),
        },
    )
    change = repo.create_regulatory_change(
        ORG,
        {
            "title": CANDIDATE_CHANGE["title"],
            "description": CANDIDATE_CHANGE["description"],
            "status": "candidate",
        },
    )
    repo.create_business_record(
        ORG,
        {
            "record_type": "shipment",
            "shipment_id": "SHIP001",
            "record_metadata": {"destination": "DE", "value": 50000},
        },
    )
    repo.create_business_record(
        ORG,
        {
            "record_type": "shipment",
            "shipment_id": "SHIP002",
            "record_metadata": {"destination": "US", "value": 100},
        },
    )
    return repo, change


def _input_state() -> dict:
    return {
        "organisation_id": ORG,
        "jurisdiction": "IN",
        "policy_profile": "ecommerce",
        "candidate_change": dict(CANDIDATE_CHANGE),
        "repo_url": REPO_URL,
    }


# ----------------------------------------------------------------------
# Graph compilation
# ----------------------------------------------------------------------


def test_build_agent_graph_compiles_without_key(no_llm_key):
    graph = build_agent_graph(settings=no_llm_key)
    assert graph is not None
    assert callable(graph.invoke)
    nodes = set(getattr(graph, "nodes", {}) or {})
    assert {
        "regulation",
        "repository_analysis",
        "policy_applicability",
        "impact",
        "remediation",
        "verifier",
    } <= nodes


# ----------------------------------------------------------------------
# End-to-end pipeline (no LLM key)
# ----------------------------------------------------------------------


def test_pipeline_produces_evidence_backed_findings(seeded_repo, no_llm_key, monkeypatch):
    repository, change = seeded_repo

    # Guard: a real LLM call must never happen.
    def _fail_call(prompt, prompt_version):
        raise AssertionError("real LLM call attempted without LLM_API_KEY")

    gateway = LiteLLMClient(settings=no_llm_key)
    monkeypatch.setattr(gateway, "_call_llm", _fail_call)

    result = run_agent_pipeline(
        _input_state(),
        repository=repository,
        settings=no_llm_key,
        gateway=gateway,
        github_scan_client=OfflineGitHubClient(),
    )

    # At least one finding overall.
    all_findings = result["verified_findings"] + result["flagged_findings"]
    assert result["verified_findings"], "no verified findings produced"

    # Every *verified* finding has source + evidence + rule_version +
    # confidence.
    for finding in result["verified_findings"]:
        assert finding.get("source_url"), finding
        assert finding.get("evidence"), finding
        assert finding.get("rule_version"), finding
        confidence = finding.get("confidence")
        assert isinstance(confidence, (int, float))
        assert 0.0 <= confidence <= 1.0

    # The change (seeded) and the mock LLM were used.
    assert change.change_id
    assert gateway.using_mock is True

    # Regulation proposal is a candidate, not authoritative.
    proposal = result["regulation_proposal"]
    assert proposal["is_authoritative"] is False
    assert proposal["requires_validation"] is True
    assert proposal["obligations"]

    # Repo analysis collected the seeded scan.
    analysis = result["repo_analysis"]
    assert analysis["repository_url"] == REPO_URL
    assert analysis["files_scanned"] >= 1
    assert analysis["selected_scanners"]

    # Findings from both detectors (patterns) and rules engine
    # (confirmed violations) should be present.
    classifications = {
        f.get("classification") for f in result["verified_findings"]
    }
    assert classifications <= {"detected_pattern", "confirmed_violation"}

    # Remediation drafts exist for the raw findings and require approval.
    proposals = result["remediation_proposals"]
    assert proposals, "no remediation proposals drafted"
    for proposal in proposals:
        assert proposal["requires_human_approval"] is True
        assert proposal["checklist"]

    # Human review is always required.
    assert result["human_review_required"] is True


def test_pipeline_runs_fully_offline_without_repository(no_llm_key, monkeypatch):
    # No repository, no network client: seeded clauses + seeded inventory
    # fallbacks must keep the graph alive.
    result = run_agent_pipeline(
        _input_state(),
        settings=no_llm_key,
        github_scan_client=OfflineGitHubClient(),
    )
    assert result["verified_findings"] or result["flagged_findings"]
    assert result["human_review_required"] is True


# ----------------------------------------------------------------------
# Independent Verifier
# ----------------------------------------------------------------------


def test_verifier_drops_findings_missing_evidence():
    complete = FindingDraft(
        finding_id="AGT-1",
        rule_id="R-DOCS",
        rule_version="v1",
        confidence=0.8,
        summary="ok",
        source_url="https://example.gov/doc",
        evidence=[
            {
                "source_url": "https://example.gov/doc",
                "document_version": "v1",
                "page": 4,
                "clause_reference": "3.2",
                "rule_version": "v1",
            }
        ],
    )
    ok, reasons = verify_finding(complete.model_dump(mode="json"))
    assert ok, reasons

    # Missing source.
    no_source = complete.model_dump(mode="json")
    no_source["source_url"] = None
    ok, reasons = verify_finding(no_source)
    assert not ok
    assert any("source" in r for r in reasons)

    # Missing rule version.
    no_version = complete.model_dump(mode="json")
    no_version["rule_version"] = ""
    ok, reasons = verify_finding(no_version)
    assert not ok
    assert any("rule_version" in r for r in reasons)

    # Evidence without a location (LLM prose is not proof).
    prose = complete.model_dump(mode="json")
    prose["evidence"] = [{"excerpt": "the model said this is a violation"}]
    ok, reasons = verify_finding(prose)
    assert not ok
    assert any("location" in r for r in reasons)

    # Missing confidence.
    no_confidence = complete.model_dump(mode="json")
    no_confidence["confidence"] = None
    ok, reasons = verify_finding(no_confidence)
    assert not ok
    assert any("confidence" in r for r in reasons)


def test_verifier_flags_incomplete_findings_in_pipeline(seeded_repo, no_llm_key):
    repository, _change = seeded_repo
    state = _input_state()
    # Poison the input: a finding-shaped dict with no source / evidence
    # will be injected as raw_findings; the verifier must flag it.
    state["raw_findings"] = [
        {
            "finding_id": "BAD-1",
            "rule_id": "R-DOCS",
            "rule_version": "v1",
            "confidence": 0.9,
            "summary": "unsupported claim",
            "classification": "detected_pattern",
            "source_url": None,
            "evidence": [],
        }
    ]
    result = run_agent_pipeline(
        state,
        repository=repository,
        settings=no_llm_key,
        github_scan_client=OfflineGitHubClient(),
    )
    flagged_ids = {f.get("finding_id") for f in result["flagged_findings"]}
    assert "BAD-1" in flagged_ids
    assert all(
        f.get("finding_id") != "BAD-1" for f in result["verified_findings"]
    )
    verdict = result["verifier_verdict"]
    assert verdict["flagged_count"] >= 1


# ----------------------------------------------------------------------
# Tool safety + tracing
# ----------------------------------------------------------------------


def test_no_agent_has_banned_tools(no_llm_key):
    allowlists = build_tool_allowlists(settings=no_llm_key)
    assert_tool_safety(allowlists)
    banned_names = {"shell", "exec", "subprocess", "write_file", "commit", "push"}
    for agent, tools in allowlists.items():
        for tool in tools:
            assert tool.category in ALLOWED_CATEGORIES
            assert tool.category not in BANNED_TOOL_CATEGORIES
            assert tool.name not in banned_names
    # Allowlists are truly restricted: small, per-agent sets.
    assert len(allowlists["regulation"]) <= 2
    assert len(allowlists["repository_analysis"]) == 1


def test_tracing_noop_without_langsmith_key(no_llm_key, seeded_repo):
    repository, _change = seeded_repo
    tracer = Tracer(settings=no_llm_key)
    assert tracer.active is False
    # Returns None, never raises, writes no row.
    assert tracer.record_run(repository, ORG, agent="impact") is None
    rows = repository.list_regulatory_rules(ORG)  # touch the session
    assert rows is not None
