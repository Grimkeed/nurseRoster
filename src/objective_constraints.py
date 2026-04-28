import pulp
from nurse_scheduling import parse_nurse_instance
from pulp_model import build_model

def add_objective_and_soft_constraints(model, x, data):
    """
    Adds soft constraint variables and a full objective function to the existing model.
    """

    nurses = sorted(data["staff"].keys())
    shifts = sorted(data["shifts"].keys())
    days = list(range(data["horizon"]))

    # ============================================================
    # Soft variables
    # ============================================================

    under = pulp.LpVariable.dicts(
        "under",
        (days, shifts),
        lowBound=0,
        cat=pulp.LpContinuous
    )

    over = pulp.LpVariable.dicts(
        "over",
        (days, shifts),
        lowBound=0,
        cat=pulp.LpContinuous
    )

    # Penalize shift-on and shift-off requests
    pen_on = []
    pen_off = []

    # ============================================================
    # Modify coverage constraints to allow under/over coverage
    # ============================================================
    for entry in data["cover_requirements"]:
        d = entry["day"]
        s = entry["shift"]
        requirement = entry["requirement"]

        # Replace the hard coverage constraint from Step 3:
        # sum(x) >= requirement
        # with:
        # sum(x) + under - over = requirement

        model.constraints.pop(f"Coverage_{d}_{s}")  # remove old hard constraint

        model += (
            pulp.lpSum(x[n][d][s] for n in nurses)
            + under[d][s]
            - over[d][s]
            == requirement,
            f"SoftCoverage_{d}_{s}"
        )

    # ============================================================
    # Create penalty expressions for requests
    # ============================================================

    # SHIFT-ON requests:
    # penalty = weight * (1 - x[n][d][s])
    for req in data["shift_on_requests"]:
        n = req["emp"]
        d = req["day"]
        s = req["shift"]
        w = req["weight"]

        expr = w * (1 - x[n][d][s])
        pen_on.append(expr)

    # SHIFT-OFF requests:
    # penalty = weight * x[n][d][s]
    for req in data["shift_off_requests"]:
        n = req["emp"]
        d = req["day"]
        s = req["shift"]
        w = req["weight"]

        expr = w * x[n][d][s]
        pen_off.append(expr)

    # ============================================================
    # Build the objective function
    # ============================================================
    total_penalty = []

    # 1. Under coverage penalties
    for entry in data["cover_requirements"]:
        d = entry["day"]
        s = entry["shift"]
        wu = entry["weight_under"]
        total_penalty.append(wu * under[d][s])

    # 2. Over coverage penalties
    for entry in data["cover_requirements"]:
        d = entry["day"]
        s = entry["shift"]
        wo = entry["weight_over"]
        total_penalty.append(wo * over[d][s])

    # 3. Request violations
    total_penalty += pen_on
    total_penalty += pen_off

    # Set the model objective
    model += pulp.lpSum(total_penalty), "TotalPenalty"

    return model, under, over


# ------------------------------------------------------------
# Test run (optional)
# ------------------------------------------------------------
if __name__ == "__main__":
    data = parse_nurse_instance("nurse_scheduling.txt")
    model, x = build_model(data)
    model, under, over = add_objective_and_soft_constraints(model, x, data)

    print("Objective and soft constraints added.")
    print("Model now ready for solving in Step 5.")
