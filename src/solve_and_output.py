import pulp
import pandas as pd
from nurse_scheduling import parse_nurse_instance
from pulp_model import build_model
from objective_constraints import add_objective_and_soft_constraints
from validate_solution import validate_solution

def extract_schedule(x, data):
    """
    Convert the PuLP decision variables into a pandas DataFrame schedule table.
    """

    nurses = sorted(data["staff"].keys())
    shifts = sorted(data["shifts"].keys())
    days = list(range(data["horizon"]))

    # Create empty table
    table = pd.DataFrame(index=nurses, columns=days)

    for n in nurses:
        for d in days:
            assigned_shift = "Off"
            for s in shifts:
                if pulp.value(x[n][d][s]) > 0.5:
                    assigned_shift = s
                    break
            table.loc[n, d] = assigned_shift

    return table


def main():
    # ------------------------------------------------------------
    # Step 1: Read and parse data
    # ------------------------------------------------------------
    data = parse_nurse_instance("nurse_scheduling.txt")

    # ------------------------------------------------------------
    # Step 2: Build the base model (hard constraints)
    # ------------------------------------------------------------
    model, x = build_model(data)

    # ------------------------------------------------------------
    # Step 3: Add soft constraints + objective function
    # ------------------------------------------------------------
    model, under, over = add_objective_and_soft_constraints(model, x, data)

    # ------------------------------------------------------------
    # Step 4: Solve the model
    # ------------------------------------------------------------
    print("Solving model... please wait.")
    model.solve(pulp.PULP_CBC_CMD(msg=1))  # msg=1 for full solver log

    print("Solution status:", pulp.LpStatus[model.status])
    if pulp.LpStatus[model.status] != "Optimal":
        print("Warning: solution may be suboptimal or infeasible.")

    # ------------------------------------------------------------
    # Step 5: Extract schedule and print
    # ------------------------------------------------------------
    schedule = extract_schedule(x, data)

    print("\n=======================")
    print("   FINAL SCHEDULE")
    print("=======================\n")
    print(schedule)

    # Validation script
    validate_solution(data, x, model, under, over)
    
    # Optionally save to CSV
    schedule.to_csv("final_schedule.csv")
    print("\nSchedule saved to final_schedule.csv")


if __name__ == "__main__":
    main()