"""What the eval cases of the package must cover.

A request reaches a capability in two jumps. The host opens one of the package's skills
(`trigger-eval-cases.json`), then the AI chooses capabilities from the catalog (`eval-cases.json`).
`muro eval` scores a model's answers against the cases. These tests hold the cases to the package itself,
so a capability, an intent or a skill that no case asks for is seen when the project file is pushed.
"""
from collections import Counter

from store_project import CAPABILITIES, ENTRIES, ROUTING_CASES, SLUG, TRIGGER_CASES, routes

INTENTS = {(capability.id, intent["id"]) for capability in CAPABILITIES.values() for intent in capability.intents}


def test_case_ids_and_requests_are_unique():
    for cases in (ROUTING_CASES, TRIGGER_CASES):
        for field in ("id", "task"):
            repeated = [value for value, count in Counter(case[field] for case in cases).items() if count > 1]
            assert repeated == [], f"{field} used by more than one case"


def test_routing_cases_name_capabilities_and_intents_of_the_package():
    for case in ROUTING_CASES:
        for route in routes(case):
            unknown = [name for name in route.get("capabilities", []) if name not in CAPABILITIES]
            assert unknown == [], f"{case['id']} expects capabilities the package does not have"
            for selection in route.get("selections", []):
                assert (selection["capability"], selection["intent"]) in INTENTS, case["id"]
            if route["status"] != "selected":
                assert route.get("capabilities", []) == [], f"{case['id']} selects nothing, so it lists nothing"


def test_every_capability_is_the_expected_answer_of_a_routing_case():
    expected = {name for case in ROUTING_CASES for name in case["expect"].get("capabilities", [])}
    assert sorted(set(CAPABILITIES) - expected) == []


def test_routing_cases_ask_for_work_that_takes_several_capabilities():
    chains = [case["id"] for case in ROUTING_CASES if len(set(case["expect"].get("capabilities", []))) > 1]
    assert len(chains) >= 5, "the routes where capabilities work one after the other need cases of their own"


def test_routing_cases_include_requests_the_package_does_not_take():
    refused = [case["id"] for case in ROUTING_CASES if case["expect"]["status"] != "selected"]
    assert len(refused) >= 3


def test_every_skill_is_the_expected_answer_of_a_trigger_case():
    skills = {entry["name"] for entry in ENTRIES} | {SLUG}
    invoked = set()
    for case in TRIGGER_CASES:
        for answer in routes(case):
            unknown = [name for name in answer.get("skills", []) if name not in skills]
            assert unknown == [], f"{case['id']} expects skills the package does not have"
        invoked.update(case["expect"].get("skills", []))
    assert sorted({entry["name"] for entry in ENTRIES} - invoked) == []


def test_trigger_cases_include_requests_no_skill_should_take():
    abstained = [case["id"] for case in TRIGGER_CASES if case["expect"]["action"] == "abstain"]
    assert len(abstained) >= 3
