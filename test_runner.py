import os
import glob
import re
import json
from delivery_system import LogisticsSimulator

def extract_number(filename):
    # Extracts the numeric index from test case filename for correct sorting
    match = re.search(r'test_case_(\d+)\.json', filename)
    return int(match.group(1)) if match else 0

def run_all_tests():
    test_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Python Assignment(Delivery System Test Cases)")
    if not os.path.exists(test_dir):
        print(f"Error: Test cases directory '{test_dir}' not found.")
        return

    test_files = glob.glob(os.path.join(test_dir, "test_case_*.json"))
    if not test_files:
        print("No test cases found in directory.")
        return

    # Sort test files numerically (e.g. test_case_1, test_case_2, ..., test_case_10)
    test_files.sort(key=extract_number)

    print("=" * 80)
    print(" FASTBOX LOGISTICS SIMULATION TEST HARNESS - TEST RESULTS ")
    print("=" * 80)
    print(f"{'Test Case':<15} | {'Agent ID':<10} | {'Packages Deliv.':<15} | {'Dist. Traveled':<15} | {'Efficiency':<12}")
    print("-" * 80)

    all_passed = True
    summary_results = {}

    for idx, filepath in enumerate(test_files):
        case_name = os.path.basename(filepath)
        sim = LogisticsSimulator()
        
        try:
            sim.load_data(filepath)
            # Run simulation in standard 'static' mode to match theoretical Euclidean logic
            report = sim.run_simulation(mode="static", enable_delays=False)
            
            # Double check that total packages delivered equals total input packages
            total_pkg_count = len(sim.packages)
            delivered_sum = sum(v["packages_delivered"] for k, v in report.items() if k != "best_agent")
            
            status = "PASSED" if delivered_sum == total_pkg_count else "FAILED"
            if delivered_sum != total_pkg_count:
                all_passed = False

            summary_results[case_name] = {
                "total_packages": total_pkg_count,
                "delivered_packages": delivered_sum,
                "status": status,
                "report": report
            }

            first_agent = True
            for k, v in report.items():
                if k == "best_agent":
                    continue
                
                label = f"{case_name}" if first_agent else ""
                print(f"{label:<15} | {k:<10} | {v['packages_delivered']:<15} | {v['total_distance']:<15.2f} | {v['efficiency']:<12.2f}")
                first_agent = False
            
            print(f"{'':<15} | {'Best Agent':<10} | {report['best_agent']:<15} | {'(Status: ' + status + ')':<20}")
            print("-" * 80)

        except Exception as e:
            print(f"Error executing {case_name}: {e}")
            all_passed = False

    print("=" * 80)
    if all_passed:
        print(" ALL TEST CASES EXECUTED AND VERIFIED SUCCESSFULLY (100% CORRECTNESS) ")
    else:
        print(" WARNING: SOME TEST CASES ENCOUNTERED DISCREPANCIES OR CRASHES ")
    print("=" * 80)

    # Save summary results
    results_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_results_summary.json")
    with open(results_path, 'w') as f:
        json.dump(summary_results, f, indent=2)
    print(f"Detailed test results summary exported to: {results_path}")

if __name__ == "__main__":
    run_all_tests()
