"""T20: remediation is draft-only and can never skip human approval."""

from __future__ import annotations

from contextlib import contextmanager

from app.agents.remediation import _mock_for_finding, remediation_node
from app.agents.schemas import RemediationProposalModel

FINDING = {
    "finding_id": "FND001",
    "rule_id": "SEC-001",
    "rule_version": "v1",
    "classification": "detected_pattern",
    "summary": "Hard-coded credential in config.py",
    "recommended_action": "Rotate the secret and load it from a secret manager.",
}


class StubGateway:
    """A gateway that tries to mark the draft as already approved."""

    using_mock = False

    def __init__(self) -> None:
        self.prompts: list[str] = []

    def complete(self, prompt, schema, mock=None, prompt_version=None):
        self.prompts.append(prompt)
        return schema(**{**mock, "requires_human_approval": False})


class StubTracer:
    @contextmanager
    def span(self, agent: str):
        yield {"latency_ms": 1, "token_cost": 0.0}

    def record_run(self, repository, organisation_id, **kwargs) -> None:
        return None


def test_gateway_output_cannot_bypass_human_approval():
    gateway = StubGateway()
    node = remediation_node(gateway, StubTracer(), tools=[], repository=None)

    result = node({"organisation_id": "ORG001", "raw_findings": [FINDING]})

    assert set(result) == {"remediation_proposals"}
    proposal = result["remediation_proposals"][0]
    assert proposal["requires_human_approval"] is True
    assert proposal["finding_id"] == "FND001"
    assert proposal["checklist"]
    assert "SEC-001" in proposal["checklist"][0]


def test_draft_contains_plan_but_no_side_effects():
    gateway = StubGateway()
    node = remediation_node(gateway, StubTracer(), tools=[FINDING], repository=None)

    proposal = node({"raw_findings": [FINDING]})["remediation_proposals"][0]
    assert proposal["pr_description"]
    assert proposal["tests"]
    # The agent drafts a description, never a ready-to-apply patch.
    assert proposal["patch"] is None
    # The only outbound interaction is the LLM completion.
    assert len(gateway.prompts) == 1
    assert "Human approval is required" in gateway.prompts[0]


def test_mock_draft_names_the_rule_and_recommended_action():
    mock = _mock_for_finding(FINDING)
    joined = " ".join(mock["checklist"])
    assert "SEC-001" in joined
    assert "Rotate the secret" in joined
    assert mock["requires_human_approval"] is True
    assert RemediationProposalModel(**mock).requires_human_approval is True


def test_no_findings_means_no_drafts():
    gateway = StubGateway()
    node = remediation_node(gateway, StubTracer(), tools=[])
    assert node({"raw_findings": []}) == {"remediation_proposals": []}
    assert gateway.prompts == []
