#!/usr/bin/env python3
"""Master test runner for ocr-vision-v2 test suites."""

import os
import sys
import time
import unittest
from typing import Any, List, Tuple

# Ensure repository root is on sys.path
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from tests.test_crop_assets import TestCropAssets
from tests.test_pipeline_integration import TestPipelineIntegration
from tests.test_plan_batching import TestPlanBatching
from tests.test_rasterize_pages import TestRasterizePages
from tests.test_schemas_and_prompts import TestSchemasAndPrompts
from tests.test_stitch_book import TestStitchBook


class StructuredTestResult(unittest.TestResult):
    """Custom test result collector that records execution details per test."""

    def __init__(self) -> None:
        super().__init__()
        self.records: List[Tuple[str, str, float, str, str]] = []
        self._test_start_time = 0.0

    def startTest(self, test: unittest.TestCase) -> None:
        super().startTest(test)
        self._test_start_time = time.perf_counter()

    def addSuccess(self, test: unittest.TestCase) -> None:
        super().addSuccess(test)
        duration = time.perf_counter() - self._test_start_time
        suite_name = test.__class__.__name__
        test_name = test._testMethodName
        self.records.append((suite_name, test_name, duration, "PASS", ""))

    def addFailure(self, test: unittest.TestCase, err: Any) -> None:
        super().addFailure(test, err)
        duration = time.perf_counter() - self._test_start_time
        suite_name = test.__class__.__name__
        test_name = test._testMethodName
        self.records.append((suite_name, test_name, duration, "FAIL", str(err[1])))

    def addError(self, test: unittest.TestCase, err: Any) -> None:
        super().addError(test, err)
        duration = time.perf_counter() - self._test_start_time
        suite_name = test.__class__.__name__
        test_name = test._testMethodName
        self.records.append((suite_name, test_name, duration, "ERROR", str(err[1])))

    def addSkip(self, test: unittest.TestCase, reason: str) -> None:
        super().addSkip(test, reason)
        duration = time.perf_counter() - self._test_start_time
        suite_name = test.__class__.__name__
        test_name = test._testMethodName
        self.records.append((suite_name, test_name, duration, "SKIP", reason))


def main() -> None:
    """Run all test suites and report structured results."""
    suites = [
        ("TestRasterizePages", TestRasterizePages),
        ("TestCropAssets", TestCropAssets),
        ("TestSchemasAndPrompts", TestSchemasAndPrompts),
        ("TestPipelineIntegration", TestPipelineIntegration),
        ("TestPlanBatching", TestPlanBatching),
        ("TestStitchBook", TestStitchBook),
    ]

    master_suite = unittest.TestSuite()
    loader = unittest.TestLoader()

    for _, test_class in suites:
        master_suite.addTests(loader.loadTestsFromTestCase(test_class))

    print("=" * 80)
    print("OCR-VISION-V2 AUTOMATED TEST HARNESS")
    print("=" * 80)
    print(f"Discovered test cases: {master_suite.countTestCases()}")
    print("-" * 80)

    start_total = time.perf_counter()
    result = StructuredTestResult()
    master_suite.run(result)
    total_duration = time.perf_counter() - start_total

    print(f"{'SUITE':<26} {'TEST METHOD':<36} {'TIME (s)':<10} {'STATUS'}")
    print("-" * 80)

    for suite_name, test_name, duration, status, message in result.records:
        status_display = status
        print(f"{suite_name:<26} {test_name:<36} {duration:>8.4f}s  [{status_display}]")
        if message and status in ("FAIL", "ERROR"):
            print(f"    --> Details: {message.strip()}")

    print("=" * 80)
    total_run = result.testsRun
    failures = len(result.failures)
    errors = len(result.errors)
    skipped = len(result.skipped)
    passed = total_run - failures - errors - skipped

    print(f"SUMMARY:")
    print(f"  Total executed: {total_run}")
    print(f"  Passed:         {passed}")
    print(f"  Failures:       {failures}")
    print(f"  Errors:         {errors}")
    print(f"  Skipped:        {skipped}")
    print(f"  Total duration: {total_duration:.4f} seconds")
    print("=" * 80)

    if failures == 0 and errors == 0:
        print("OVERALL VERDICT: ALL TESTS PASSED (EXIT CODE 0)")
        sys.exit(0)
    else:
        print("OVERALL VERDICT: TEST FAILURES DETECTED (EXIT CODE 1)")
        sys.exit(1)


if __name__ == "__main__":
    main()
