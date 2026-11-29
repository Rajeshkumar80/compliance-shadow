"""Restricted per-agent tool allowlists (README §7).

Agents receive only the tools they need, and **none** of the tools provide
shell access, network *write* access, or repository *write* access (writes
to the user's GitHub repository). Every tool is a thin read/compute wrapper
around an existing module:

- ingestion ``fetch_url`` (network read, secret-redacting, seeded offline)
- RAG ``RagRetriever.retrieve`` (seeded clauses when offline)
- repository reads via the ``Repository`` interface (rule/record/evidence
  list methods — no entity creation)
- the read-only repo scanner (SSRF-allowlisted, static analysis only)
- the deterministic compliance rules engine

``BANNED_TOOL_CATEGORIES`` documents the categories that never appear;
``assert_tool_safety`` enforces it at graph build time.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Optional

from app.config import Settings, get_settings
from app.compliance import rules_engine
from app.repository.repository import Repository
from app.ingestion.document_fetch import fetch_url
from app.rag.retriever import RagRetriever
from app.repo_scanner.scanner import run_scan

ALLOWED_CATEGORIES = {"read", "compute"}
BANNED_TOOL_CATEGORIES = {"shell", "network-write", "repo-write"}


@dataclass(frozen=True)
class Tool:
    """A restricted callable exposed to exactly one agent."""

    name: str
    description: str
    category: str  # one of ALLOWED_CATEGORIES
    fn: Callable[..., Any]


# ----------------------------------------------------------------------
# Tool factories (all read/compute only)
# ----------------------------------------------------------------------


def make_fetch_source_document() -> Tool:
    return Tool(
        name="fetch_source_document",
        description="Fetch a published regulatory document by URL (read-only, secret-redacting, seeded offline).",
        category="read",
        fn=fetch_url,
    )


def make_retrieve_clauses(repository: Optional[Repository]) -> Tool:
    retriever = RagRetriever(repository=repository)

    def _retrieve(query: str, top_k: int = 5, organisation_id: str = "ORG001"):
        return retriever.retrieve(query, top_k=top_k, organisation_id=organisation_id)

    return Tool(
        name="retrieve_policy_clauses",
        description="RAG retrieval of policy clauses with rule_id + rule_version (seeded offline).",
        category="compute",
        fn=_retrieve,
    )


def make_list_rules(repository: Optional[Repository]) -> Tool:
    def _list_rules(organisation_id: str = "ORG001", limit: int = 1000):
        if repository is None:
            return [], 0
        return repository.list_regulatory_rules(
            organisation_id, limit=limit, offset=0
        )

    return Tool(
        name="list_regulatory_rules",
        description="Read the organisation's versioned regulatory rules.",
        category="read",
        fn=_list_rules,
    )


def make_list_rule_evidence(repository: Optional[Repository]) -> Tool:
    def _list_evidence(rule_id: str, organisation_id: str = "ORG001", limit: int = 10):
        if repository is None:
            return [], 0
        return repository.list_rule_evidence(
            rule_id, organisation_id, limit=limit, offset=0
        )

    return Tool(
        name="list_rule_evidence",
        description="Read clause-level evidence rows for a rule (document_version, page, clause_reference).",
        category="read",
        fn=_list_evidence,
    )


def make_list_records(repository: Optional[Repository]) -> Tool:
    def _list_records(organisation_id: str = "ORG001", limit: int = 1000):
        if repository is None:
            return [], 0
        return repository.list_business_records(
            organisation_id, limit=limit, offset=0
        )

    return Tool(
        name="list_business_records",
        description="Read the organisation's business records (products / shipments).",
        category="read",
        fn=_list_records,
    )


def make_run_repo_scan(repository: Optional[Repository], settings: Settings) -> Tool:
    from app.repo_scanner.github_client import GitHubClient

    def _scan(
        url: str,
        jurisdiction: Optional[str] = None,
        policy_profile: Optional[str] = None,
        organisation_id: str = "ORG001",
        client: Optional[GitHubClient] = None,
    ):
        # Read-only static scan; SSRF-allowlisted URL, no code execution,
        # no writes to the user's repository. Findings are stored only in
        # the local compliance store.
        return run_scan(
            url,
            jurisdiction=jurisdiction,
            policy_profile=policy_profile,
            repository=repository,
            organisation_id=organisation_id,
            client=client or GitHubClient(token=settings.github_token),
        )

    return Tool(
        name="run_repo_scan",
        description="Read-only static repository scan (github.com only; no code execution, no repo writes).",
        category="read",
        fn=_scan,
    )


def make_evaluate_rules() -> Tool:
    return Tool(
        name="evaluate_rules",
        description="Deterministic applicability evaluation (dates, jurisdiction, profile, thresholds).",
        category="compute",
        fn=rules_engine.evaluate_rules,
    )


# ----------------------------------------------------------------------
# Per-agent allowlists
# ----------------------------------------------------------------------


def build_tool_allowlists(
    repository: Optional[Repository] = None,
    settings: Optional[Settings] = None,
    github_scan_client: Any = None,
) -> dict[str, list[Tool]]:
    """Return the restricted tool set for each agent.

    ``github_scan_client`` (a read-only GitHubClient) is injected into the
    repo-scan tool so tests and callers can pin the offline seeded
    inventory without any network.
    """
    settings = settings or get_settings()

    scan_tool = make_run_repo_scan(repository, settings)
    if github_scan_client is not None:
        base_fn = scan_tool.fn

        def _scan_with_client(url, **kwargs):
            return base_fn(
                url, client=github_scan_client, **kwargs
            )

        scan_tool = Tool(scan_tool.name, scan_tool.description, "read", _scan_with_client)

    return {
        "regulation": [
            make_fetch_source_document(),
            make_list_rule_evidence(repository),
        ],
        "repository_analysis": [
            scan_tool,
        ],
        "policy_applicability": [
            make_retrieve_clauses(repository),
            make_list_rules(repository),
            make_list_rule_evidence(repository),
        ],
        "impact": [
            make_list_rules(repository),
            make_list_records(repository),
            make_list_rule_evidence(repository),
            make_evaluate_rules(),
        ],
        "remediation": [
            # Drafting only: no external tools beyond evidence reads.
            make_list_rule_evidence(repository),
        ],
        "verifier": [
            make_list_rule_evidence(repository),
        ],
    }


def assert_tool_safety(allowlists: dict[str, list[Tool]]) -> None:
    """Fail loudly if any tool grants a banned capability."""
    for agent, tools in allowlists.items():
        for tool in tools:
            if tool.category not in ALLOWED_CATEGORIES:
                raise RuntimeError(
                    f"tool {tool.name!r} for agent {agent!r} has category "
                    f"{tool.category!r}; allowed: {sorted(ALLOWED_CATEGORIES)}"
                )
            if tool.category in BANNED_TOOL_CATEGORIES:
                raise RuntimeError(
                    f"banned tool {tool.name!r} granted to agent {agent!r}"
                )
