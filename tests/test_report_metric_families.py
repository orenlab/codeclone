# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

from typing import Any, cast

from codeclone.report.document.metrics import _normalize_metrics_families


def test_registry_order_and_optional_coverage_join() -> None:
    expected = [
        "complexity",
        "coupling",
        "cohesion",
        "dependencies",
        "dead_code",
        "health",
        "coverage_adoption",
        "api_surface",
        "overloaded_modules",
        "security_surfaces",
    ]
    assert list(_normalize_metrics_families(None, scan_root=".")) == expected
    assert (
        list(_normalize_metrics_families({"coverage_join": {}}, scan_root="."))
        == expected
    )
    result = _normalize_metrics_families(
        {
            "coverage_join": {
                "items": [
                    {"qualname": "gap", "scope_gap_hotspot": True},
                    {"qualname": "hot", "coverage_hotspot": True},
                ]
            }
        },
        scan_root=".",
    )
    assert list(result) == [*expected, "coverage_join"]
    join = cast(dict[str, Any], result["coverage_join"])
    assert [item["qualname"] for item in join["items"]] == ["hot", "gap"]


def test_summary_counts_stay_with_their_family() -> None:
    result = _normalize_metrics_families(
        {
            "complexity": {
                "functions": [{}, {}],
                "summary": {"average": 3.456, "max": 5, "high_risk": 2},
            },
            "coupling": {"summary": {"average": 1.25, "max": 7, "high_risk": 3}},
            "cohesion": {"summary": {"max": 4, "low_cohesion": 1}},
        },
        scan_root=".",
    )
    assert cast(dict[str, object], result["complexity"])["summary"] == {
        "total": 2,
        "average": 3.46,
        "max": 5,
        "high_risk": 2,
    }
    assert cast(dict[str, object], result["coupling"])["summary"] == {
        "total": 0,
        "average": 1.25,
        "max": 7,
        "high_risk": 3,
    }
    assert cast(dict[str, object], result["cohesion"])["summary"] == {
        "total": 0,
        "average": 0.0,
        "max": 4,
        "low_cohesion": 1,
    }


def test_dead_code_prefers_observed_counts_and_canonical_binding() -> None:
    dead = {
        "summary": {"critical": 8, "suppressed": 9},
        "items": [{"confidence": " HIGH "}],
        "suppressed_items": [
            {
                "suppressed_by": [
                    {"rule": "z"},
                    {"rule": " a "},
                    {"rule": "a"},
                    {"rule": " "},
                ]
            }
        ],
    }
    section = cast(
        dict[str, Any],
        _normalize_metrics_families({"dead_code": dead}, scan_root=".")["dead_code"],
    )
    assert section["summary"] == {"total": 1, "high_confidence": 1, "suppressed": 1}
    item = section["suppressed_items"][0]
    assert item["suppression_rule"] == "a"
    assert item["suppression_source"] == "inline_codeclone"
    assert [binding["rule"] for binding in item["suppressed_by"]] == ["a", "z"]
    legacy = _normalize_metrics_families(
        {"dead_code": {"summary": dead["summary"]}}, scan_root="."
    )
    assert cast(dict[str, object], legacy["dead_code"])["summary"] == {
        "total": 0,
        "high_confidence": 8,
        "suppressed": 9,
    }


def test_detection_filters_blank_signals_without_reordering() -> None:
    result = _normalize_metrics_families(
        {
            "overloaded_modules": {
                "detection": {
                    "size_signals": ["b", " ", "a"],
                    "dependency_signals": ["x"],
                    "shape_signals": ["y"],
                }
            }
        },
        scan_root=".",
    )
    detection = cast(dict[str, Any], result["overloaded_modules"])["detection"]
    assert detection["size_signals"] == ["b", "a"]
    assert detection["dependency_signals"] == ["x"]
    assert detection["shape_signals"] == ["y"]
