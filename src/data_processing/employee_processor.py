import src
import json
from config.companies import AI_FOCUSED_BIG_TECH
example_companies = ["facebook", "microsoft", "nvidia"]

def process_employee_data(jsonl):
    """
    Extract key fields from employee data for matching
    """
    processed_employees = []
    
    with open(jsonl, 'r') as f:
        for line in f:
            employee = json.loads(line)
            
            # Extract key matching fields
            processed = {
                'pdl_id': employee.get('id'),
                'full_name': employee.get('full_name'),
                'first_name': employee.get('first_name'), 
                'last_name': employee.get('last_name'),
                'middle_name': employee.get('middle_name'),
                'location': extract_location(employee),
                'current_company': get_current_company(employee),
                'previous_companies': get_previous_companies(employee),
                'last_known_role': get_last_role(employee),
                'last_big_tech_departure_date': get_last_big_tech_departure(employee, AI_FOCUSED_BIG_TECH), # correct the implementation of it
                'linkedin_url': employee.get('linkedin_url'),
                'skills': employee.get('skills', []),
                'education': extract_education(employee)
            }
            
            processed_employees.append(processed)
    
    return processed_employees

def extract_location(employee):
    """Extract current location for geographic matching"""
    return {
        'country': employee.get('location_country'),

        'job_location': {
            'locality': employee.get('job_company_location_locality'),
            'region': employee.get('job_company_location_region'),
            'country': employee.get('job_company_location_country')
        }
    }

def get_current_company(employee):
    """Get current employer - check if end_date is null"""
    experiences = employee.get('experience', [])
    
    # First check the primary/current job from top-level fields
    if employee.get('job_company_name'):
        return {
            'name': employee.get('job_company_name'),
            'start_date': employee.get('job_start_date'),
            'title': employee.get('job_title'),
            'role': employee.get('job_title_role'),
            'sub_role': employee.get('job_title_sub_role'),
            'levels': employee.get('job_title_levels', [])
        }
    
    # Fallback: look for experiences without end_date
    for exp in experiences:
        if exp.get('end_date') is None:  # No end date means current
            return {
                'name': exp.get('company', {}).get('name'),
                'start_date': exp.get('start_date'),
                'title': exp.get('title', {}).get('name'),
                'role': exp.get('title', {}).get('role'),
                'sub_role': exp.get('title', {}).get('sub_role'),
                'levels': exp.get('title', {}).get('levels', []),
                'is_primary': exp.get('is_primary', False)
            }
    return None

def get_previous_companies(employee):
    """Get all previous employers (those with end_date)"""
    experiences = employee.get('experience', [])
    previous = []
    
    for exp in experiences:
        if exp.get('end_date') is not None:  # Has end date means previous
            previous.append({
                'name': exp.get('company', {}).get('name'),
                'start_date': exp.get('start_date'),
                'end_date': exp.get('end_date'),
                'title': exp.get('title', {}).get('name'),
                'role': exp.get('title', {}).get('role'),
                'sub_role': exp.get('title', {}).get('sub_role'),
                'levels': exp.get('title', {}).get('levels', [])
            })
    
    return previous

def get_last_role(employee):
    """Get the most recent role information"""
    # Use current job info first
    if employee.get('job_title'):
        return {
            'title': employee.get('job_title'),
            'role': employee.get('job_title_role'),
            'sub_role': employee.get('job_title_sub_role'),
            'levels': employee.get('job_title_levels', []),
            'company': employee.get('job_company_name')
        }
    
    # Fallback to experience array
    experiences = employee.get('experience', [])
    if experiences:
        # Sort by start_date to get most recent
        sorted_exp = sorted(experiences, 
                           key=lambda x: x.get('start_date', ''), 
                           reverse=True)
        recent = sorted_exp[0]
        return {
            'title': recent.get('title', {}).get('name'),
            'role': recent.get('title', {}).get('role'),
            'sub_role': recent.get('title', {}).get('sub_role'),
            'levels': recent.get('title', {}).get('levels', []),
            'company': recent.get('company', {}).get('name')
        }
    
    return None

def get_last_big_tech_departure(employee, big_tech_companies):
    """
    Get detailed info about when they left their last big tech job
    Returns: {company, departure_date, role, title, levels} or None
    """
    experiences = employee.get('experience', [])
    
    # Look for big tech departures (experiences with end_date)
    big_tech_departures = []
    
    for exp in experiences:
        company_name = exp.get('company', {}).get('name', '').lower()
        end_date = exp.get('end_date')
        
        if (company_name in [c.lower() for c in big_tech_companies] and 
            end_date is not None):  # They left (has end_date)
            
            departure_info = {
                'company': exp.get('company', {}).get('name'),
                'departure_date': end_date,
                'role': exp.get('title', {}).get('role'),
                'sub_role': exp.get('title', {}).get('sub_role'),
                'title': exp.get('title', {}).get('name'),
                'levels': exp.get('title', {}).get('levels', []),
                'start_date': exp.get('start_date'),
                'duration_years': calculate_duration(exp.get('start_date'), end_date)
            }
            
            big_tech_departures.append(departure_info)
    
    # Return the most recent big tech departure
    if big_tech_departures:
        # Sort by departure_date to get most recent
        sorted_departures = sorted(big_tech_departures, 
                                 key=lambda x: x.get('departure_date', ''), 
                                 reverse=True)
        return sorted_departures[0]
    
    return None

def calculate_duration(start_date, end_date):
    """Calculate approximate duration in years"""
    if not start_date or not end_date:
        return None
    
    try:
        # Parse dates (assuming YYYY-MM format)
        start_year = int(start_date.split('-')[0])
        start_month = int(start_date.split('-')[1]) if '-' in start_date else 1
        
        end_year = int(end_date.split('-')[0])
        end_month = int(end_date.split('-')[1]) if '-' in end_date else 12
        
        duration = (end_year - start_year) + (end_month - start_month) / 12
        return round(duration, 1)
    except:
        return None

def extract_education(employee):
    """Extract education information"""
    education = employee.get('education', [])
    edu_info = []
    
    for edu in education:
        if not edu:
            continue
            
        # Handle None values in nested structure
        school = edu.get('school') or {}
        location = school.get('location') or {}
        
        edu_info.append({
            'school': school.get('name'),
            'degrees': edu.get('degrees', []),
            'majors': edu.get('majors', []),
            'minors': edu.get('minors', []),
            'start_date': edu.get('start_date'),
            'end_date': edu.get('end_date'),
            'location': {
                'locality': location.get('locality'),
                'region': location.get('region'),
                'country': location.get('country')
            }
        })
    
    return edu_info

def generate_name_variations(employee):
    """
    Generate different name formats for matching against incorporation records
    """
    first = employee.get('first_name', '').strip()
    last = employee.get('last_name', '').strip()
    middle = employee.get('middle_name', '').strip()
    full = employee.get('full_name', '').strip()
    
    variations = set()
    
    if first and last:
        variations.add(f"{first} {last}")
        variations.add(f"{last}, {first}")
        variations.add(f"{first.upper()} {last.upper()}")
        variations.add(f"{first.title()} {last.title()}")
        
        if middle:
            variations.add(f"{first} {middle} {last}")
            variations.add(f"{first} {middle[0]}. {last}" if len(middle) > 0 else f"{first} {last}")
            variations.add(f"{last}, {first} {middle}")
            variations.add(f"{last}, {first} {middle[0]}." if len(middle) > 0 else f"{last}, {first}")
    
    if full:
        variations.add(full)
        variations.add(full.upper())
        variations.add(full.title())
    
    # Remove empty strings and None values
    return list(filter(lambda x: x and x.strip(), variations))

def save_batch_to_file(records, filename, mode='a'):
    """Save records to JSONL file"""
    with open(filename, mode) as out:
        for record in records:
            out.write(json.dumps(record) + "\n")

def main():
    for company in example_companies:
        INPUT_PATH = f"./data/raw/pdl_employees/{company}_employees.jsonl"
        OUTPUT_PATH = f"./data/processed/pdl_employees/{company}_employees.jsonl"

        print(f"Processing {company}'s employees.")
        records = process_employee_data(INPUT_PATH)

        save_batch_to_file(
            records,
            OUTPUT_PATH,
            mode='a'
        )

if __name__ == "__main__":
    main()