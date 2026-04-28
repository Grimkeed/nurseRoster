# validate_solution.py

import pulp

def validate_solution(data, x, model, under=None, over=None):
    """
    Validates the solved nurse scheduling model.

    Outputs:
    - Hard constraint feasibility
    - Soft constraint penalty breakdown
    - Total penalty score
    - Consistency check vs model objective
    - Final validation score & pass/fail flag
    """

    print("\n==========================")
    print("  VALIDATION REPORT")
    print("==========================\n")

    valid = True
    nurses = sorted(data["staff"].keys())
    shifts = sorted(data["shifts"].keys())
    days = list(range(data["horizon"]))

    # Recomputed penalties from soft constraints
    penalty_under = 0
    penalty_over = 0
    penalty_on   = 0
    penalty_off  = 0

    # ------------------------------------------------------------
    # HARD CONSTRAINTS
    # ------------------------------------------------------------

    # 1. One shift per day
    print("Checking: one shift per nurse per day...")
    for n in nurses:
        for d in days:
            total = sum(x[n][d][s].value() for s in shifts)
            if total > 1 + 1e-6:
                print(f"❌ Nurse {n} works {total} shifts on day {d}")
                valid = False

    # 2. Mandatory days off
    print("Checking: mandatory days off...")
    for n, offs in data["days_off"].items():
        for d in offs:
            for s in shifts:
                if x[n][d][s].value() > 0.5:
                    print(f"❌ {n} assigned on required off-day {d}")
                    valid = False

    # 3. Forbidden successions
    print("Checking: forbidden shift successions...")
    for s1, sdata in data["shifts"].items():
        for s2 in sdata["forbidden"]:
            for n in nurses:
                for d in days[:-1]:
                    if x[n][d][s1].value() > 0.5 and x[n][d+1][s2].value() > 0.5:
                        print(f"❌ {n} works {s1} on {d} and forbidden successor {s2} on {d+1}")
                        valid = False

    # 4. Shift limits
    print("Checking: per-shift limits...")
    for n, nd in data["staff"].items():
        limits = nd["shift_limits"]
        for s in shifts:
            worked = sum(x[n][d][s].value() for d in days)
            if s in limits and worked > limits[s] + 1e-6:
                print(f"❌ {n} works {worked} of {s}, limit is {limits[s]}")
                valid = False

    # 5. Total minutes
    print("Checking: minimum/maximum minutes...")
    for n, nd in data["staff"].items():
        minutes = sum(
            x[n][d][s].value() * data["shifts"][s]["length"]
            for d in days for s in shifts
        )
        if minutes < nd["min_total_minutes"] - 1e-6:
            print(f"❌ {n}: {minutes} < min {nd['min_total_minutes']}")
            valid = False
        if minutes > nd["max_total_minutes"] + 1e-6:
            print(f"❌ {n}: {minutes} > max {nd['max_total_minutes']}")
            valid = False

    # 6. Coverage
    print("Checking: shift coverage...")
    for cov in data["cover_requirements"]:
        d = cov["day"]
        s = cov["shift"]
        req = cov["requirement"]
        assigned = sum(x[n][d][s].value() for n in nurses)
        if assigned + 1e-6 < req:
            print(f"❌ Undercoverage: day {d} shift {s}, assigned {assigned}, required {req}")
            valid = False


    # ============================================================
    # SOFT CONSTRAINTS
    # ============================================================

    print("\nChecking soft constraints...")

    # Under-coverage penalty
    if under is not None:
        for cov in data["cover_requirements"]:
            d = cov["day"]
            s = cov["shift"]
            penalty_under += cov["weight_under"] * under[d][s].value()

    # Over-coverage penalty
    if over is not None:
        for cov in data["cover_requirements"]:
            d = cov["day"]
            s = cov["shift"]
            penalty_over += cov["weight_over"] * over[d][s].value()

    # Shift-on requests
    for req in data["shift_on_requests"]:
        n, d, s, w = req["emp"], req["day"], req["shift"], req["weight"]
        if x[n][d][s].value() < 0.5:
            penalty_on += w

    # Shift-off requests
    for req in data["shift_off_requests"]:
        n, d, s, w = req["emp"], req["day"], req["shift"], req["weight"]
        if x[n][d][s].value() > 0.5:
            penalty_off += w


    # ------------------------------------------------------------
    # SOFT PENALTY BREAKDOWN & TOTAL SCORE
    # ------------------------------------------------------------

    print("\nSoft penalty breakdown:")
    print(f"  Undercoverage:   {penalty_under}")
    print(f"  Overcoverage:    {penalty_over}")
    print(f"  Shift-ON viol.:  {penalty_on}")
    print(f"  Shift-OFF viol.: {penalty_off}")

    total_penalty = penalty_under + penalty_over + penalty_on + penalty_off

    print(f"\nTOTAL VALIDATION SCORE = {total_penalty}")

    # ------------------------------------------------------------
    # CHECK AGAINST MODEL OBJECTIVE
    # ------------------------------------------------------------
    model_obj = pulp.value(model.objective)
    print(f"MODEL OBJECTIVE     = {model_obj}")

    if abs(total_penalty - model_obj) < 1e-3:
        print("✓ Objective matches computed total penalty.")
    else:
        print("❌ Objective mismatch detected!")
        valid = False

    # ------------------------------------------------------------
    # Final status
    # ------------------------------------------------------------
    print("\n==========================")
    print("  VALIDATION RESULT")
    print("==========================")

    if valid:
        print("✓ VALID SCHEDULE")
    else:
        print("✗ INVALID SCHEDULE")

    print(f"Validation score: {total_penalty}\n")

    # Return both validity and numeric score
    return valid, total_penalty