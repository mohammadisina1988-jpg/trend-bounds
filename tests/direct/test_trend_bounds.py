from datetime import date, timedelta
import json
import re

import pytest


BASE = "https://api.npmjs.org/downloads/range/"


@pytest.fixture
def contract(direct_deploy):
    return direct_deploy("contracts/trend_bounds.py", sdk_version="v0.2.16")


def supply(vm, start, values, package="semver", reverse=False, edit=None):
    day = date.fromisoformat(start)
    rows = [{"day": (day + timedelta(days=index)).isoformat(), "downloads": value}
            for index, value in enumerate(values)]
    end = rows[-1]["day"]
    payload = {"start": start, "end": end, "package": package, "downloads": rows[::-1] if reverse else rows}
    if edit:
        edit(payload)
    url = f"{BASE}{start}:{end}/{package}"
    vm.mock_web(re.escape(url), {"status": 200, "body": json.dumps(payload).encode()})


def test_exact_odd_drawdown_and_threshold_ambiguity(direct_vm, contract, direct_bob):
    supply(direct_vm, "2024-06-01", [1, 10, 3, 12])
    with direct_vm.prank(direct_bob):
        profile = contract.observe("semver", "2024-06-01", 4)
    assert direct_vm.run_validator() is True
    assert profile["radius"] == 4 and profile["drawdown_witness"] == [1, 2]
    assert profile["lower"] == [0, 6, 6, 8] and profile["upper"] == [5, 7, 7, 16]
    assert contract.crossing(profile["id"], 6) == {"earliest_possible": 1, "latest_guaranteed": 1}
    assert contract.crossing(profile["id"], 7) == {"earliest_possible": 1, "latest_guaranteed": 3}
    assert contract.crossing(profile["id"], 9) == {"earliest_possible": 3, "latest_guaranteed": None}


def test_merge_finds_cross_boundary_witness_and_has_same_content_id_as_direct_fetch(direct_vm, contract):
    supply(direct_vm, "2024-06-01", [1, 10])
    supply(direct_vm, "2024-06-03", [3, 12])
    left = contract.observe("semver", "2024-06-01", 2)
    right = contract.observe("semver", "2024-06-03", 2)
    assert left["radius"] == right["radius"] == 0
    direct_vm.clear_mocks()
    merged = contract.merge(left["id"], right["id"])
    assert merged["radius"] == 4 and merged["drawdown_witness"] == [1, 2]
    assert contract.get_profile(merged["id"]) == merged
    supply(direct_vm, "2024-06-01", [1, 10, 3, 12])
    assert contract.observe("semver", "2024-06-01", 4) == merged
    with direct_vm.expect_revert("Expected adjacent profiles"):
        contract.merge(right["id"], left["id"])


def test_validator_requires_exact_samples_and_normalizes_row_order(direct_vm, contract):
    supply(direct_vm, "2024-06-01", [1, 10, 3])
    before = contract.observe("semver", "2024-06-01", 3)
    direct_vm.clear_mocks()
    supply(direct_vm, "2024-06-01", [1, 10, 3], reverse=True)
    assert direct_vm.run_validator() is True
    direct_vm.clear_mocks()
    supply(direct_vm, "2024-06-01", [2, 10, 3])
    assert direct_vm.run_validator() is False
    after = contract.observe("semver", "2024-06-01", 3)
    assert before["radius"] == after["radius"] and before["id"] != after["id"]


@pytest.mark.parametrize("edit", [
    lambda body: body.update(package="other"),
    lambda body: body["downloads"].pop(),
    lambda body: body["downloads"][-1].update(day="2024-06-01"),
    lambda body: body["downloads"][0].update(downloads=True),
])
def test_invalid_source_fails_closed(direct_vm, contract, edit):
    supply(direct_vm, "2024-06-01", [10, 20], edit=edit)
    with direct_vm.expect_revert("Invalid or incomplete npm download evidence"):
        contract.observe("semver", "2024-06-01", 2)


def test_validates_url_components_before_network_call(direct_vm, contract):
    for package, start, days in [("foo/bar", "2024-06-01", 3), ("semver", "2024-02-30", 3), ("semver", "2024-06-01", 15)]:
        with direct_vm.expect_revert("Invalid package or archive window"):
            contract.observe(package, start, days)
