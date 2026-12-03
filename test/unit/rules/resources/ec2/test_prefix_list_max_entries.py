"""
Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
SPDX-License-Identifier: MIT-0
"""

import pytest

from cfnlint.rules.resources.ectwo.PrefixListMaxEntries import PrefixListMaxEntries


@pytest.fixture(scope="module")
def rule():
    rule = PrefixListMaxEntries()
    yield rule


_TEMPLATE = {
    "Parameters": {"Env": {"Type": "String", "AllowedValues": ["dev", "prod"]}},
    "Conditions": {
        "IsProd": {"Fn::Equals": [{"Ref": "Env"}, "prod"]},
        "IsDev": {"Fn::Equals": [{"Ref": "Env"}, "dev"]},
    },
    "Resources": {"Bucket": {"Type": "AWS::S3::Bucket"}},
}


def _entries(count):
    return [{"Cidr": f"10.0.{i}.0/24"} for i in range(count)]


_PROD_ONLY_ENTRY = {
    "Fn::If": ["IsProd", {"Cidr": "10.0.9.0/24"}, {"Ref": "AWS::NoValue"}]
}
_DEV_ONLY_ENTRY = {
    "Fn::If": ["IsProd", {"Ref": "AWS::NoValue"}, {"Cidr": "10.0.9.0/24"}]
}


@pytest.mark.parametrize(
    "name,instance,expected",
    [
        (
            "Valid - fewer Entries than MaxEntries",
            {"MaxEntries": 5, "Entries": _entries(2)},
            [],
        ),
        (
            "Valid - Entries equal to MaxEntries",
            {"MaxEntries": 2, "Entries": _entries(2)},
            [],
        ),
        (
            "Valid - MaxEntries as a string",
            {"MaxEntries": "2", "Entries": _entries(2)},
            [],
        ),
        ("Valid - no Entries", {"MaxEntries": 2}, []),
        ("Valid - no MaxEntries", {"Entries": _entries(3)}, []),
        ("Valid - empty Entries", {"MaxEntries": 2, "Entries": []}, []),
        ("Valid - Entries not a list", {"MaxEntries": 2, "Entries": "x"}, []),
        ("Valid - not an object", [], []),
        (
            "Valid - MaxEntries from a Ref",
            {"MaxEntries": {"Ref": "Env"}, "Entries": _entries(3)},
            [],
        ),
        (
            "Valid - Entries from a Ref",
            {"MaxEntries": 2, "Entries": {"Ref": "Env"}},
            [],
        ),
        (
            "Valid - Entries from a GetAtt",
            {"MaxEntries": 2, "Entries": {"Fn::GetAtt": ["Bucket", "Arn"]}},
            [],
        ),
        (
            "Valid - MaxEntries follows the condition of an entry",
            {
                "MaxEntries": {"Fn::If": ["IsProd", 3, 2]},
                "Entries": [*_entries(2), _PROD_ONLY_ENTRY],
            },
            [],
        ),
        (
            "Valid - MaxEntries follows the condition of an entry in the else branch",
            {
                "MaxEntries": {"Fn::If": ["IsProd", 2, 3]},
                "Entries": [*_entries(2), _DEV_ONLY_ENTRY],
            },
            [],
        ),
        (
            "Valid - Entries and MaxEntries on complementary conditions",
            {
                "MaxEntries": {"Fn::If": ["IsDev", 2, 3]},
                "Entries": {"Fn::If": ["IsProd", _entries(3), _entries(2)]},
            },
            [],
        ),
        (
            "Invalid - more Entries than MaxEntries",
            {"MaxEntries": 2, "Entries": _entries(3)},
            ["3 Entries is more than the MaxEntries of 2"],
        ),
        (
            "Invalid - more Entries than MaxEntries as a string",
            {"MaxEntries": "2", "Entries": _entries(3)},
            ["3 Entries is more than the MaxEntries of 2"],
        ),
        (
            "Invalid - a conditional entry goes over MaxEntries",
            {"MaxEntries": 2, "Entries": [*_entries(2), _PROD_ONLY_ENTRY]},
            ["3 Entries is more than the MaxEntries of 2"],
        ),
        (
            "Invalid - Properties behind a condition, NoValue branch skipped",
            {
                "Fn::If": [
                    "IsProd",
                    {"MaxEntries": 2, "Entries": _entries(3)},
                    {"Ref": "AWS::NoValue"},
                ]
            },
            ["3 Entries is more than the MaxEntries of 2"],
        ),
        (
            "Invalid - MaxEntries too small in the else branch",
            {"MaxEntries": {"Fn::If": ["IsProd", 3, 1]}, "Entries": _entries(2)},
            ["2 Entries is more than the MaxEntries of 1"],
        ),
    ],
)
@pytest.mark.parametrize("template", [_TEMPLATE], indirect=True)
def test_validate(name, instance, expected, rule, validator):
    errs = list(rule.validate(validator, {}, instance, {}))
    assert [err.message for err in errs] == expected, f"Test {name!r} got {errs!r}"
    for err in errs:
        assert err.rule is not None
        assert list(err.path) == ["Entries"]
