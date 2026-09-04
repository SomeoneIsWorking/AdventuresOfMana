#!/usr/bin/env python3
"""Run the complete local real-data verification gate."""

from __future__ import annotations

import argparse
import sys

import check_source_policy
import check_structure
from verification import assets, gameplay, rendering, support
from verification.support import Context, VerificationError


def check_source_boundary(ctx: Context) -> None:
    ctx.section("source policy and architecture structure gates")
    ctx.require(check_source_policy.selftest() == 0, "source-policy self-test failed")
    _, policy_failures = check_source_policy.violations(ctx.root)
    ctx.require(not policy_failures, "; ".join(policy_failures))
    ctx.require(check_structure.selftest() == 0, "structure self-test failed")
    structure_failures = check_structure.violations(check_structure.scan(ctx.root))
    ctx.require(not structure_failures, "; ".join(structure_failures))


def verify(ctx: Context) -> None:
    check_source_boundary(ctx)
    rendering.build_and_check_gpu(ctx)
    rendering.check_shader_pack(ctx)
    archive = rendering.require_real_data(ctx)
    rendering.check_shipping_renderers(ctx, archive)

    # After mandatory build/data/presentation preconditions, collect every
    # independent parser and gameplay failure before returning nonzero.
    rendering.check_runtime_preflight_negatives(ctx)
    assets.check_corpus_identity(ctx, archive)
    assets.check_single_entry(ctx, archive)
    assets.check_parsers(ctx)
    gameplay.check_gameplay(ctx)
    assets.check_frontier_and_api(ctx)
    assets.check_generated_tables(ctx)


def selftest() -> int:
    results = (
        support.selftest(),
        check_source_policy.selftest(),
        check_structure.selftest(),
    )
    if any(results):
        print("VERIFIER SELFTEST FAILED")
        return 1
    print("verifier selftest: all positive and negative discriminators passed")
    return 0


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--selftest",
        action="store_true",
        help="exercise verifier discriminators without game files or a build",
    )
    return parser.parse_args()


def main() -> int:
    arguments = parse_arguments()
    if arguments.selftest:
        return selftest()
    ctx = Context()
    try:
        verify(ctx)
    except (OSError, UnicodeError, VerificationError) as error:
        print(f"VERIFY FAILED: {error}", file=sys.stderr)
        return 1
    if ctx.failures:
        print(f"FAILURES ABOVE: {len(ctx.failures)} independent check(s) failed")
        return 1
    print("ALL PARSERS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
