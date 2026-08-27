from database import get_test_results


def check_regressions(
    item_name,
    baseline_version,
    new_version
):
    """
    Compare test results from two versions.

    Regression rule:

    Baseline = PASS
    New      = FAIL
    """

    baseline_results = get_test_results(
        item_name,
        baseline_version
    )

    new_results = get_test_results(
        item_name,
        new_version
    )

    baseline_map = {}

    for result in baseline_results:

        test_id = result[0]
        status = result[5]

        baseline_map[test_id] = status

    regressions = []

    for result in new_results:

        test_id = result[0]
        test_name = result[1]
        new_status = result[5]

        old_status = baseline_map.get(
            test_id
        )

        if (
            old_status == "PASS"
            and new_status == "FAIL"
        ):

            regressions.append({
                "test_id": test_id,
                "test_name": test_name,
                "baseline": old_status,
                "new": new_status,
                "result": "REGRESSION"
            })

    return regressions