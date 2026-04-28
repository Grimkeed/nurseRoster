

import json
import os

def parse_nurse_instance(filename="nurse_scheduling.txt"):
    
    base_dir = os.path.dirname(os.path.abspath(__file__))
    filepath = os.path.join(base_dir, filename)

    data = {
        "horizonDays": 0,
        "shifts": {},
        "staff": {},
        "shiftOnRequests": [],
        "shiftOffRequests": [],
        "coverRequirements": []
    }
    
    current_section = None
    
    for line in filepath.strip().split('\n'):
        line = line.strip()
        # Skip empty lines and comments
        if not line or line.startswith('#'):
            continue
            
        # Track the current section
        if line.startswith('SECTION_'):
            current_section = line
            continue
            
        # Parse based on the active section
        if current_section == "SECTION_HORIZON":
            data["horizonDays"] = int(line)
            
        elif current_section == "SECTION_SHIFTS":
            parts = line.split(',')
            data["shifts"][parts[0]] = {
                "lengthMins": int(parts[1]),
                "cannotFollow": parts[2].split('|') if len(parts) > 2 and parts[2] else []
            }
            
        elif current_section == "SECTION_STAFF":
            parts = line.split(',')
            staff_id = parts[0]
            max_shifts = {s.split('=')[0]: int(s.split('=')[1]) for s in parts[1].split('|')}
            data["staff"][staff_id] = {
                "maxShifts": max_shifts,
                "maxTotalMinutes": int(parts[2]),
                "minTotalMinutes": int(parts[3]),
                "maxConsecutiveShifts": int(parts[4]),
                "minConsecutiveShifts": int(parts[5]),
                "minConsecutiveDaysOff": int(parts[6]),
                "maxWeekends": int(parts[7]),
                "daysOff": [] # Populated in the next section
            }
            
        elif current_section == "SECTION_DAYS_OFF":
            parts = line.split(',')
            staff_id = parts[0]
            days_off = [int(d) for d in parts[1:]]
            if staff_id in data["staff"]:
                data["staff"][staff_id]["daysOff"].extend(days_off)
                
        elif current_section == "SECTION_SHIFT_ON_REQUESTS":
            parts = line.split(',')
            data["shiftOnRequests"].append({
                "employeeId": parts[0], "day": int(parts[1]), 
                "shiftId": parts[2], "weight": int(parts[3])
            })
            
        elif current_section == "SECTION_SHIFT_OFF_REQUESTS":
            parts = line.split(',')
            data["shiftOffRequests"].append({
                "employeeId": parts[0], "day": int(parts[1]), 
                "shiftId": parts[2], "weight": int(parts[3])
            })
            
        elif current_section == "SECTION_COVER":
            parts = line.split(',')
            data["coverRequirements"].append({
                "day": int(parts[0]), "shiftId": parts[1], 
                "requirement": int(parts[2]), "weightUnder": int(parts[3]), 
                "weightOver": int(parts[4])
            })

    return data

# Usage example (assuming 'raw_text' contains your file string):
# parsed_data = parse_nurse_schedule(raw_text)
# print(json.dumps(parsed_data, indent=2))