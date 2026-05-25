import os
import sys
import json
from delivery_system import LogisticsSimulator

# ANSI Escape Codes for Rich Terminal Styling
RESET = "\033[0m"
BOLD = "\033[1m"
UNDERLINE = "\033[4m"

# Foreground Colors
BLACK = "\033[30m"
RED = "\033[31m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
BLUE = "\033[34m"
MAGENTA = "\033[35m"
CYAN = "\033[36m"
WHITE = "\033[37m"

# Background Colors
BG_BLUE = "\033[44m"
BG_CYAN = "\033[46m"
BG_BLACK = "\033[40m"

def print_header(title):
    print(f"\n{BOLD}{CYAN}" + "=" * 80 + f"{RESET}")
    print(f"{BOLD}{BG_BLUE}{WHITE}  {title.center(76)}  {RESET}")
    print(f"{BOLD}{CYAN}" + "=" * 80 + f"{RESET}\n")

def print_status_bar(mode, delays, dynamic_agent):
    delays_str = f"{GREEN}ON{RESET}" if delays else f"{RED}OFF{RESET}"
    agent_str = f"{GREEN}ACTIVE{RESET}" if dynamic_agent else f"{RED}INACTIVE{RESET}"
    print(f"{BOLD}{WHITE}SYSTEM STATUS:  "
          f"Assignment Mode: {YELLOW}{mode.upper()}{RESET}  |  "
          f"Traffic Delays: {delays_str}  |  "
          f"Mid-Day Events: {agent_str}{RESET}\n")

def display_report_card(report):
    # Using pure ASCII characters to prevent Windows terminal UnicodeEncodeErrors
    print(f"{BOLD}{YELLOW}+------------------------------------------------------------------------------+{RESET}")
    print(f"{BOLD}{YELLOW}|                          DELIVERY SIMULATION REPORT                          |{RESET}")
    print(f"{BOLD}{YELLOW}+----------------------+--------------------------+----------------------------+{RESET}")
    print(f"{BOLD}{YELLOW}|      Agent ID        |    Packages Delivered    |       Total Distance       |{RESET}")
    print(f"{BOLD}{YELLOW}+----------------------+--------------------------+----------------------------+{RESET}")

    best_agent = report.get("best_agent")
    
    for k, v in report.items():
        if k == "best_agent":
            continue
        best_marker = f" *BEST*" if k == best_agent else ""
        print(f"{BOLD}{YELLOW}|{RESET}  {k:<8}{best_marker:<10} {BOLD}{YELLOW}|{RESET}            {v['packages_delivered']:<13} {BOLD}{YELLOW}|{RESET}          {v['total_distance']:<18.2f} {BOLD}{YELLOW}|{RESET}")

    print(f"{BOLD}{YELLOW}+----------------------+--------------------------+----------------------------+{RESET}")
    print(f"{BOLD}{YELLOW}|  {RESET}{BOLD}Most Efficient Performer (Best Agent): {GREEN}{best_agent:<40}{RESET}{BOLD}{YELLOW}|{RESET}")
    print(f"{BOLD}{YELLOW}+------------------------------------------------------------------------------+{RESET}")

def run_single_simulation(filepath, mode="static", enable_delays=False, new_agent=None):
    sim = LogisticsSimulator()
    sim.load_data(filepath)
    
    print(f"{BOLD}{CYAN}Loading input data from {os.path.basename(filepath)}...{RESET}")
    print(f"Loaded {len(sim.warehouses)} Warehouses, {len(sim.agents)} Agents, and {len(sim.packages)} Packages.")
    
    report = sim.run_simulation(mode=mode, enable_delays=enable_delays, new_agent_event=new_agent)
    
    # Save output to report.json
    output_path = "report.json"
    with open(output_path, 'w') as f:
        json.dump(report, f, indent=2)
    print(f"{GREEN}✔ Simulation completed. Output report saved to '{output_path}'{RESET}\n")

    # Render Visual ASCII Map
    print(f"{BOLD}{MAGENTA}🗺️ ROUTE VISUALIZATION GRID:{RESET}")
    print(sim.render_ascii_map())
    
    # Render Report Card
    display_report_card(report)
    
    # Export CSV for top performer
    csv_path = "top_performer.csv"
    sim.export_csv(csv_path)

def select_test_case():
    test_dir = "Python Assignment(Delivery System Test Cases)"
    if not os.path.exists(test_dir):
        print(f"{RED}Error: Test case directory '{test_dir}' not found.{RESET}")
        return None
    
    import glob
    test_files = glob.glob(os.path.join(test_dir, "test_case_*.json"))
    if not test_files:
        print(f"{RED}No test case files found in '{test_dir}'.{RESET}")
        return None
    
    # Sort files numerically
    import re
    def extract_num(f):
        match = re.search(r'test_case_(\d+)\.json', f)
        return int(match.group(1)) if match else 0
    test_files.sort(key=extract_num)
    
    print(f"{BOLD}{YELLOW}Choose a Test Case to Simulate:{RESET}")
    for idx, filepath in enumerate(test_files):
        print(f"  [{idx + 1}] {os.path.basename(filepath)}")
        
    try:
        choice = int(input(f"\nSelect Case ID (1-{len(test_files)}): ").strip())
        if 1 <= choice <= len(test_files):
            return test_files[choice - 1]
        else:
            print(f"{RED}Invalid Selection.{RESET}")
    except ValueError:
        print(f"{RED}Please enter a valid number.{RESET}")
    return None

def main():
    mode = "static"
    enable_delays = False
    simulate_agent_join = False
    
    # Default dynamic agent event config
    dynamic_agent_config = {
        "id": "A4",
        "location": [50.0, 50.0],
        "trigger_package_index": 2
    }

    while True:
        os.system('cls' if os.name == 'nt' else 'clear')
        print_header("FASTBOX MYSTERY DELIVERY SYSTEM OPERATION CONTROLLER")
        print_status_bar(mode, enable_delays, simulate_agent_join)
        
        print(f"{BOLD}{WHITE}MAIN CONTROLLER SELECTIONS:{RESET}")
        print(f"  [{CYAN}1{RESET}] Run Simulation on Base Case (`base_case.json`)")
        print(f"  [{CYAN}2{RESET}] Run Automated Test Runner across all 10 Test Cases")
        print(f"  [{CYAN}3{RESET}] Toggle Assignment Mode (Current: {YELLOW}{mode.upper()}{RESET})")
        print(f"  [{CYAN}4{RESET}] Toggle Traffic/Weather Delays (Current: {YELLOW}{'ON' if enable_delays else 'OFF'}{RESET})")
        print(f"  [{CYAN}5{RESET}] Toggle Mid-Day Dynamic Agent Joining Event (Current: {YELLOW}{'ACTIVE' if simulate_agent_join else 'INACTIVE'}{RESET})")
        print(f"  [{CYAN}6{RESET}] Run Simulation on a Specific Test Case (1-10)")
        print(f"  [{CYAN}7{RESET}] Exit Simulation Control Center")
        
        choice = input(f"\nEnter choice (1-7): ").strip()
        
        if choice == "1":
            print_header("RUNNING BASE CASE SIMULATION")
            agent_join_arg = dynamic_agent_config if simulate_agent_join else None
            run_single_simulation("base_case.json", mode=mode, enable_delays=enable_delays, new_agent=agent_join_arg)
            input(f"\nPress Enter to return to main menu...")
            
        elif choice == "2":
            print_header("RUNNING AUTOMATED TEST SUITE")
            from test_runner import run_all_tests
            run_all_tests()
            input(f"\nPress Enter to return to main menu...")
            
        elif choice == "3":
            mode = "dynamic" if mode == "static" else "static"
            
        elif choice == "4":
            enable_delays = not enable_delays
            
        elif choice == "5":
            simulate_agent_join = not simulate_agent_join
            # When active, we recommend dynamic mode to observe routing changes
            if simulate_agent_join:
                mode = "dynamic"
                print(f"\n{YELLOW}Note: Switched assignment mode to DYNAMIC to accommodate mid-day agent joining!{RESET}")
                import time
                time.sleep(1.5)
            
        elif choice == "6":
            selected_case = select_test_case()
            if selected_case:
                print_header(f"SIMULATING {os.path.basename(selected_case).upper()}")
                agent_join_arg = dynamic_agent_config if simulate_agent_join else None
                run_single_simulation(selected_case, mode=mode, enable_delays=enable_delays, new_agent=agent_join_arg)
                input(f"\nPress Enter to return to main menu...")
                
        elif choice == "7":
            print(f"\n{BOLD}{CYAN}Shutting down FastBox Operations Simulator. Have a wonderful day!{RESET}\n")
            break
        else:
            print(f"{RED}Invalid input. Please choose a selection from 1 to 7.{RESET}")
            import time
            time.sleep(1)

if __name__ == "__main__":
    main()
