import pulp

def build_model(data):
    """
    Builds the PuLP optimization model using ONLY the data structure produced
    by nurse_scheduling.py — no assumptions about the original file format.
    """

    # ------------------------------------------------------------
    # Basic sets
    # ------------------------------------------------------------
    nurses = sorted(data["staff"].keys())
    shifts = sorted(data["shifts"].keys())
    days = list(range(data["horizon"]))

    # ------------------------------------------------------------
    # Create model
    # ------------------------------------------------------------
    model = pulp.LpProblem("Nurse_Rostering", pulp.LpMinimize)

    # ------------------------------------------------------------
    # Decision variables: x[n][d][s]
    # ------------------------------------------------------------
    x = pulp.LpVariable.dicts(
        "x",
        (nurses, days, shifts),
        lowBound=0,
        upBound=1,
        cat=pulp.LpBinary
    )

    # ------------------------------------------------------------
    # 1. At most one shift per day per nurse
    # ------------------------------------------------------------
    for n in nurses:
        for d in days:
            model += (
                pulp.lpSum(x[n][d][s] for s in shifts) <= 1,
                f"OneShiftPerDay_{n}_{d}"
            )

    # ------------------------------------------------------------
    # 2. Mandatory days off
    # ------------------------------------------------------------
    for n, offs in data["days_off"].items():
        for d in offs:
            for s in shifts:
                model += (
                    x[n][d][s] == 0,
                    f"DayOff_{n}_{d}_{s}"
                )

    # ------------------------------------------------------------
    # 3. Forbidden shift successions (from SECTION_SHIFTS)
    # ------------------------------------------------------------
    for s1, sdata in data["shifts"].items():
        for s2 in sdata["forbidden"]:
            for n in nurses:
                for d in days[:-1]:
                    
                    model += (
                        x[n][d][s1] + x[n][d+1][s2] <= 1,
                        f"ForbiddenSuccession_{n}_{d}_{s1}_to_{s2}"
                    )

    # ------------------------------------------------------------
    # 4. Shift‑type limits per nurse
    # ------------------------------------------------------------
    for n, nd in data["staff"].items():
        limits = nd["shift_limits"]
        for s in shifts:
            if s in limits:
                model += (
                    pulp.lpSum(x[n][d][s] for d in days) <= limits[s],
                    f"ShiftLimit_{n}_{s}"
                )

    # ------------------------------------------------------------
    # 5. Total working minutes per nurse
    # ------------------------------------------------------------
    for n, nd in data["staff"].items():
    
        min_min = nd["min_total_minutes"]
        max_min = nd["max_total_minutes"]

        minutes_expr = pulp.lpSum(
            x[n][d][s] * data["shifts"][s]["length"]
            for d in days for s in shifts
        )

        model += (minutes_expr >= min_min, f"MinTotalMinutes_{n}")
        model += (minutes_expr <= max_min, f"MaxTotalMinutes_{n}")

    # ------------------------------------------------------------
    # 6. Coverage constraints (hard version)
    # ------------------------------------------------------------
    for req in data["cover_requirements"]:
        d = req["day"]
        s = req["shift"]
        needed = req["requirement"]

        model += (
            pulp.lpSum(x[n][d][s] for n in nurses) >= needed,
            f"Coverage_{d}_{s}"
        )
   
    # ------------------------------------------------------------
    # 7. Max consecutive shifts (hard version only)
    # ------------------------------------------------------------
    for n, nd in data["staff"].items():
        max_consec = nd["max_consecutive_shifts"]

        # For each sliding window of length max_consec+1
        for start in range(len(days) - (max_consec + 1)):
            model += (
                pulp.lpSum(
                    x[n][start+k][s]
                    for k in range(max_consec + 1)
                    for s in shifts
                ) <= max_consec,
                f"MaxConsec_{n}_{start}"
            )

    return model, x