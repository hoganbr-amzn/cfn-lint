"""
Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
SPDX-License-Identifier: MIT-0
"""

from __future__ import annotations

from typing import Any

import cfnlint.data.schemas.extensions.aws_ec2_prefixlist
from cfnlint.jsonschema import ValidationError, ValidationResult, Validator
from cfnlint.rules.jsonschema.CfnLintJsonSchema import CfnLintJsonSchema, SchemaDetails


class PrefixListMaxEntries(CfnLintJsonSchema):
    id = "E3732"
    shortdesc = "Prefix list Entries must not exceed MaxEntries"
    description = (
        "Validates that the number of Entries on an EC2 prefix list is not "
        "greater than its MaxEntries"
    )
    source_url = "https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-ec2-prefixlist.html#cfn-ec2-prefixlist-maxentries"
    tags = ["resources", "ec2"]

    def __init__(self) -> None:
        super().__init__(
            keywords=[
                "Resources/AWS::EC2::PrefixList/Properties",
            ],
            schema_details=SchemaDetails(
                module=cfnlint.data.schemas.extensions.aws_ec2_prefixlist,
                filename="max_entries.json",
            ),
        )

    def validate(
        self, validator: Validator, keywords: Any, instance: Any, schema: Any
    ) -> ValidationResult:
        if not validator.is_type(instance, "object"):
            return

        # cfnGather gathers each property on its own, so resolve the conditions
        # first to keep Entries and MaxEntries from the same scenario
        for (
            scenario_instance,
            scenario,
        ) in validator.context.conditions.evolve_from_instance(
            instance, context=validator.context
        ):
            if scenario_instance is None:
                continue
            yield from super().validate(
                validator.evolve(context=validator.context.evolve(conditions=scenario)),
                keywords,
                scenario_instance,
                schema,
            )

    def message(self, instance: Any, err: ValidationError) -> str:
        return (
            f"{len(err.instance)} Entries is more than the "
            f"MaxEntries of {err.validator_value}"
        )
