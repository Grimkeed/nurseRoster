import os

def parse_nurse_instance(filename="nurse_scheduling.txt"):
    """
    Reads and parses the nurse scheduling instance file into structured dictionaries.
    Fully robust version using UTF‑8, absolute paths, and correct STAFF parsing.
    """

    # ------------------------------------------------------------------
    # Compute absolute path (safe regardless of where program is run)
    # ------------------------------------------------------------------
    base_dir = os.path.dirname(os.path.abspath(__file__))
    filepath = os.path.join(base_dir, filename)

    # ------------------------------------------------------------------
    # Load file using UTF‑8
    # ------------------------------------------------------------------
    with open(filepath, "r", encoding="utf-8") as f:
        raw_lines = [line.rstrip("\n") for line in f]


    lines = []
    for line in raw_lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        lines.append(line)

    # ------------------------------------------------------------------
    # Section containers
    # ------------------------------------------------------------------
    horizon = None
    shifts = {}
    staff = {}
    days_off = {}
    shift_on_requests = []
    shift_off_requests = []
    cover_requirements = []

    current_section = None

    # ------------------------------------------------------------------
    # Helper functions
    # ------------------------------------------------------------------
    def parse_shift_line(line):
        # Format: ShiftID, Length, ForbiddenSuccessions...
        parts = [p.strip() for p in line.split(",")]
        shift_id = parts[0]
        length = int(parts[1])
        forbidden = [f.strip() for f in parts[2].split("|") if f.strip()]
        return shift_id, {"length": length, "forbidden": forbidden}

    def parse_staff_line(line):


        # Split emp_id from remainder
        emp_id, shfts, rest = line.split(",", 2)
        emp_id = emp_id.strip()

        shift_limits = {}        
        for token in shfts.split("|"):
            sh, lim = token.split("=")
            shift_limits[sh.strip()] = int(lim.strip())
 

        #nums = [int(x) for x in rest(",") if x]

        nums = rest.split(",")
        max_minutes = int(nums[0])
        min_minutes = int(nums[1])
        max_consec = int(nums[2])
        min_consec = int(nums[3])
        min_days_off = int(nums[4])
        max_weekends = int(nums[5])

        return emp_id, {
            "shift_limits": shift_limits,
            "max_total_minutes": max_minutes,
            "min_total_minutes": min_minutes,
            "max_consecutive_shifts": max_consec,
            "min_consecutive_shifts": min_consec,
            "min_consecutive_days_off": min_days_off,
            "max_weekends": max_weekends
        }

    # ------------------------------------------------------------------
    # Parse all sections
    # ------------------------------------------------------------------
    for line in lines:

        if line.startswith("SECTION_"):
            current_section = line
            continue

        if current_section == "SECTION_HORIZON":
            horizon = int(line)

        elif current_section == "SECTION_SHIFTS":
            shift_id, data = parse_shift_line(line)
            shifts[shift_id] = data

        elif current_section == "SECTION_STAFF":
            emp_id, data = parse_staff_line(line)
            staff[emp_id] = data

        elif current_section == "SECTION_DAYS_OFF":
            emp, rest = line.split(",", 1)
            days = [int(x) for x in rest.split(",")]
            days_off[emp] = days

        elif current_section == "SECTION_SHIFT_ON_REQUESTS":
            emp, d, s, w = line.split(",")
            shift_on_requests.append({
                "emp": emp.strip(),
                "day": int(d),
                "shift": s.strip(),
                "weight": int(w)
            })

        elif current_section == "SECTION_SHIFT_OFF_REQUESTS":
            emp, d, s, w = line.split(",")
            shift_off_requests.append({
                "emp": emp.strip(),
                "day": int(d),
                "shift": s.strip(),
                "weight": int(w)
            })

        elif current_section == "SECTION_COVER":
            d, s, req, w_under, w_over = line.split(",")
            cover_requirements.append({
                "day": int(d),
                "shift": s.strip(),
                "requirement": int(req),
                "weight_under": int(w_under),
                "weight_over": int(w_over)
            })

    # ------------------------------------------------------------------
    # Return final parsed structure
    # ------------------------------------------------------------------
    return {
        "horizon": horizon,
        "shifts": shifts,
        "staff": staff,
        "days_off": days_off,
        "shift_on_requests": shift_on_requests,
        "shift_off_requests": shift_off_requests,
        "cover_requirements": cover_requirements
    }


# ------------------------------------------------------------------
# Debug test
# ------------------------------------------------------------------
if __name__ == "__main__":
    data = parse_nurse_instance("nurse_scheduling.txt")
    from pprint import pprint
    pprint(data)
