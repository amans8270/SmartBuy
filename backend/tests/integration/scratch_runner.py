import os
import sys

# Ensure workspace root (parent of backend) is in python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))

import asyncio
import inspect
import traceback
from typing import Callable

# Import test functions
from backend.tests.integration.test_happy_path import (
    TestHappyPath,
    TestHappyPathStateChecks,
    TestEventBusIntegrity
)
from backend.tests.integration.test_rejections import (
    TestRiskRejection,
    TestConstitutionRejection,
    TestUserRejection,
    TestChainedRejections,
    TestInvalidTransitions
)
from backend.tests.integration.test_timeouts import (
    TestApprovalTimeout,
    TestExecutionTimeout,
    TestMultipleTimeoutCycles
)
from backend.tests.integration.test_recovery import TestStateRecovery

# A helper class mimicking pytest request/fixtures where needed, or just manually run
async def run_tests():
    test_classes = [
        TestHappyPath,
        TestHappyPathStateChecks,
        TestEventBusIntegrity,
        TestRiskRejection,
        TestConstitutionRejection,
        TestUserRejection,
        TestChainedRejections,
        TestInvalidTransitions,
        TestApprovalTimeout,
        TestExecutionTimeout,
        TestMultipleTimeoutCycles,
        TestStateRecovery
    ]

    passed = 0
    failed = 0

    for cls in test_classes:
        instance = cls()
        # Find all test methods
        for attr_name in dir(instance):
            if attr_name.startswith("test_"):
                method = getattr(instance, attr_name)
                print(f"Running {cls.__name__}.{attr_name}...", end="")
                try:
                    if inspect.iscoroutinefunction(method):
                        await method()
                    else:
                        method()
                    print(" PASSED")
                    passed += 1
                except Exception as e:
                    print(" FAILED")
                    traceback.print_exc()
                    failed += 1

    print("\n--------------------------------------------------")
    print(f"Test Run Finished. Passed: {passed}, Failed: {failed}")
    if failed > 0:
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(run_tests())
