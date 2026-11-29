import json

import xml.etree.ElementTree as ET

from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent

RESULTS = ROOT / "test_results"


def main():

    modules = []

    for path in sorted(
        RESULTS.glob("*.xml")
    ):

        root = ET.parse(path).getroot()

        suites = (
            [root]
            if root.tag == "testsuite"
            else list(root.findall("testsuite"))
        )

        for suite in suites:

            total = int(
                suite.get("tests", 0)
            )

            failures = int(
                suite.get("failures", 0)
            )

            errors = int(
                suite.get("errors", 0)
            )

            skipped = int(
                suite.get("skipped", 0)
            )

            passed = (
                total - failures - errors - skipped
            )

            modules.append({

                "module": path.stem,

                "total": total,

                "passed": passed,

                "failed": failures,

                "errors": errors,

                "skipped": skipped,

                "seconds": float(
                    suite.get("time", 0)
                )

            })

    if not modules:

        raise RuntimeError(
            "No actual test result XML files found"
        )

    totals = {

        key: sum(
            item[key]
            for item in modules
        )

        for key in [
            "total",
            "passed",
            "failed",
            "errors",
            "skipped",
            "seconds"
        ]

    }

    executed = (
        totals["total"] - totals["skipped"]
    )

    totals["pass_rate_percent"] = (

        totals["passed"] / executed * 100

        if executed

        else None

    )

    result = {

        "modules": modules,

        "totals": totals,

        "scope": (
            "Python automated test results only. "
            "React browser test results are reported separately."
        )

    }

    (RESULTS / "software-test-summary.json").write_text(

        json.dumps(
            result,
            indent=2
        ),

        encoding="utf-8"

    )

    print(
        json.dumps(
            result,
            indent=2
        )
    )


if __name__ == "__main__":

    main()
