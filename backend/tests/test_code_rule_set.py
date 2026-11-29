"""T22: code rule set covers every detector output and stays metadata-only."""

from __future__ import annotations

import json

import yaml

from app.repo_scanner.detectors import ALL_DETECTORS
from app.repo_scanner.github_client import seeded_inventory
from app.repo_scanner.rule_set import CODE_RULES_FILE, get_code_rule, list_code_rules


def test_every_seeded_finding_has_a_documented_rule():
    emitted = set()
    for detector in ALL_DETECTORS:
        for finding in detector.run(seeded_inventory()):
            emitted.add(finding["check_id"])

    assert emitted
    for check_id in emitted:
        rule = get_code_rule(check_id)
        assert rule is not None, f"{check_id} missing from rules/code/mapping.json"
        assert rule["title"] and rule["remediation"]


def test_catalogue_ids_are_unique():
    ids = [rule["check_id"] for rule in list_code_rules()]
    assert len(ids) == len(set(ids))
    assert "SEC-001" in ids


def test_semgrep_rules_reference_known_check_ids():
    data = yaml.safe_load(
        (CODE_RULES_FILE.parent / "semgrep.yaml").read_text(encoding="utf-8")
    )
    ids = {rule["check_id"] for rule in list_code_rules()}
    assert data["rules"]
    for rule in data["rules"]:
        assert rule["metadata"]["check_id"] in ids


def test_mapping_is_valid_json():
    data = json.loads(CODE_RULES_FILE.read_text(encoding="utf-8"))
    assert data["rules"]
