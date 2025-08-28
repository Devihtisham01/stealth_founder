import json
import os
from typing import List, Dict, Any

def safe_string_get(obj, key, default=''):
    """
    Safely get string value from dict, handling None and non-string values
    """
    if not isinstance(obj, dict):
        return default
    
    value = obj.get(key, default)
    if value is None:
        return default
    if not isinstance(value, str):
        return str(value) if value else default
    return value.strip()

def safe_list_get(obj, key, default=None):
    """
    Safely get list value from dict
    """
    if default is None:
        default = []
    
    if not isinstance(obj, dict):
        return default
    
    value = obj.get(key, default)
    if not isinstance(value, list):
        return default
    return value

def calculate_founder_potential_score(employee):
    """
    Score employee based on founder potential indicators (0-10 scale)
    """
    if not isinstance(employee, dict):
        return 0
    
    score = 0
    
    # 1. Recent big tech departure (0-3 points) - Most important factor
    departure = employee.get('last_big_tech_departure')
    if departure and isinstance(departure, dict):
        departure_date = departure.get('departure_date', '')
        if departure_date:
            if departure_date >= '2024-01':
                score += 3
            elif departure_date >= '2023-01':
                score += 2.5
            elif departure_date >= '2022-01':
                score += 2
            elif departure_date >= '2020-01':
                score += 1
    
    # 2. Relevant role/experience (0-2 points)
    last_role = employee.get('last_known_role') or {}
    role = safe_string_get(last_role, 'role').lower()
    sub_role = safe_string_get(last_role, 'sub_role').lower()
    
    # High-value roles for AI/ML startups
    if role in ['engineering', 'research', 'product'] or sub_role in ['data_science', 'data_engineering', 'scientific']:
        score += 2
    elif role in ['analyst', 'sales', 'marketing', 'operations'] or sub_role in ['product_management', 'business_development', 'software']:
        score += 1.5
    elif sub_role in ['account_executive', 'solutions_engineer', 'customer_success']:
        score += 1
    
    # 3. Seniority level (0-2 points)
    levels = safe_list_get(last_role, 'levels')
    level_strings = [str(level).lower() for level in levels]
    
    if any(level in ['director', 'vp', 'cxo', 'head', 'chief'] for level in level_strings):
        score += 2
    elif any(level in ['senior', 'lead', 'principal'] for level in level_strings):
        score += 1.5
    elif any(level in ['manager'] for level in level_strings):
        score += 1
    
    # 4. Technical skills relevant to AI/ML (0-1.5 points)
    skills = safe_list_get(employee, 'skills')
    skill_strings = [skill.lower() for skill in skills if isinstance(skill, str)]
    
    # AI/ML specific skills
    ai_ml_skills = [
        'machine learning', 'artificial intelligence', 'deep learning',
        'data science', 'neural networks', 'computer vision', 'nlp',
        'tensorflow', 'pytorch', 'scikit-learn'
    ]
    
    # General tech skills
    tech_skills = [
        'python', 'javascript', 'software', 'engineering', 'api',
        'cloud', 'aws', 'docker', 'kubernetes', 'react', 'node.js'
    ]
    
    ai_skill_count = sum(1 for skill in ai_ml_skills if any(ai_skill in skill_str for skill_str in skill_strings for ai_skill in [skill]))
    tech_skill_count = sum(1 for skill in tech_skills if any(tech_skill in skill_str for skill_str in skill_strings for tech_skill in [skill]))
    
    if ai_skill_count >= 2:
        score += 1.5
    elif ai_skill_count >= 1 or tech_skill_count >= 3:
        score += 1
    elif tech_skill_count >= 1:
        score += 0.5
    
    # 5. Location in startup hub (0-1 point)
    location = employee.get('location') or {}
    job_location = location.get('job_location') or {}
    region = safe_string_get(job_location, 'region').lower()
    locality = safe_string_get(job_location, 'locality').lower()
    
    # Tier 1 startup hubs
    tier1_regions = ['california', 'washington']
    tier1_cities = ['san francisco', 'palo alto', 'mountain view', 'seattle', 'bellevue']
    
    # Tier 2 startup hubs
    tier2_regions = ['new york', 'texas', 'massachusetts']
    tier2_cities = ['new york', 'austin', 'boston', 'cambridge', 'brooklyn']
    
    if region in tier1_regions or locality in tier1_cities:
        score += 1
    elif region in tier2_regions or locality in tier2_cities:
        score += 0.5
    
    # 6. Education from top schools (0-1 point)
    education = safe_list_get(employee, 'education')
    top_schools = [
        'stanford', 'mit', 'harvard', 'berkeley', 'carnegie mellon',
        'georgia tech', 'caltech', 'university of washington',
        'princeton', 'yale', 'columbia', 'cornell'
    ]
    
    for edu in education:
        if isinstance(edu, dict):
            school = safe_string_get(edu, 'school').lower()
            if any(top_school in school for top_school in top_schools):
                score += 1
                break
    
    # 7. Relevant education major (0-0.5 points)
    for edu in education:
        if isinstance(edu, dict):
            majors = safe_list_get(edu, 'majors')
            major_strings = [major.lower() for major in majors if isinstance(major, str)]
            
            relevant_majors = [
                'computer science', 'electrical engineering', 'data science',
                'mathematics', 'statistics', 'physics', 'machine learning'
            ]
            
            if any(major in major_str for major_str in major_strings for major in relevant_majors):
                score += 0.5
                break
    
    return round(score, 1)

def get_founder_qualification_reasons(employee):
    """
    Return list of reasons why employee qualified as potential founder
    """
    reasons = []
    
    # Big tech departure
    departure = employee.get('last_big_tech_departure')
    if departure and isinstance(departure, dict):
        company = departure.get('company')
        date = departure.get('departure_date')
        role = departure.get('role')
        if company and date:
            reason_text = f"Left {company} in {date}"
            if role:
                reason_text += f" as {role}"
            reasons.append(reason_text)
    
    # Current/last role
    last_role = employee.get('last_known_role') or {}
    role = last_role.get('role')
    title = last_role.get('title')
    levels = safe_list_get(last_role, 'levels')
    
    if title and role:
        role_text = f"Role: {title}"
        if levels:
            role_text += f" ({', '.join(str(level) for level in levels)})"
        reasons.append(role_text)
    
    # Technical skills
    skills = safe_list_get(employee, 'skills')
    ai_ml_skills_found = []
    tech_skills_found = []
    
    for skill in skills:
        if isinstance(skill, str):
            skill_lower = skill.lower()
            if any(ai_skill in skill_lower for ai_skill in ['machine learning', 'data science', 'ai', 'neural']):
                ai_ml_skills_found.append(skill)
            elif any(tech_skill in skill_lower for tech_skill in ['python', 'javascript', 'software', 'engineering']):
                tech_skills_found.append(skill)
    
    if ai_ml_skills_found:
        reasons.append(f"AI/ML skills: {', '.join(ai_ml_skills_found[:3])}")
    elif tech_skills_found:
        reasons.append(f"Tech skills: {', '.join(tech_skills_found[:3])}")
    
    # Education
    education = safe_list_get(employee, 'education')
    top_schools_attended = []
    
    for edu in education:
        if isinstance(edu, dict):
            school = safe_string_get(edu, 'school')
            if school:
                school_lower = school.lower()
                top_schools = ['stanford', 'mit', 'harvard', 'berkeley', 'carnegie mellon']
                for top_school in top_schools:
                    if top_school in school_lower:
                        top_schools_attended.append(school)
                        break
    
    if top_schools_attended:
        reasons.append(f"Education: {', '.join(top_schools_attended[:2])}")
    
    # Location
    location = employee.get('location') or {}
    job_location = location.get('job_location') or {}
    region = safe_string_get(job_location, 'region')
    locality = safe_string_get(job_location, 'locality')
    
    startup_hubs = ['california', 'san francisco', 'seattle', 'new york', 'austin', 'boston']
    
    if any(hub in region.lower() or hub in locality.lower() for hub in startup_hubs if region or locality):
        location_str = f"{locality}, {region}" if locality and region else locality or region
        reasons.append(f"Location: {location_str}")
    
    return reasons

def qualify_potential_founders(processed_employees, min_score=4.0):
    """
    Filter employees to identify potential founders
    
    Args:
        processed_employees: List of processed employee records
        min_score: Minimum score threshold (default 4.0)
    """
    potential_founders = []
    
    print(f"Analyzing {len(processed_employees)} employees for founder potential...")
    
    score_distribution = {'0-2': 0, '2-4': 0, '4-6': 0, '6-8': 0, '8+': 0}
    
    for employee in processed_employees:
        score = calculate_founder_potential_score(employee)
        
        # Track score distribution for analysis
        if score < 2:
            score_distribution['0-2'] += 1
        elif score < 4:
            score_distribution['2-4'] += 1
        elif score < 6:
            score_distribution['4-6'] += 1
        elif score < 8:
            score_distribution['6-8'] += 1
        else:
            score_distribution['8+'] += 1
        
        if score >= min_score:
            employee_copy = employee.copy()
            employee_copy['founder_score'] = score
            employee_copy['qualification_reasons'] = get_founder_qualification_reasons(employee)
            potential_founders.append(employee_copy)
    
    # Print analysis
    print(f"\nFounder Score Distribution:")
    for range_key, count in score_distribution.items():
        print(f"  {range_key}: {count} employees")
    
    print(f"\n✅ Qualified {len(potential_founders)} employees as potential founders (score >= {min_score})")
    
    # Sort by score (highest first)
    potential_founders.sort(key=lambda x: x['founder_score'], reverse=True)
    
    return potential_founders

def process_potential_founders():
    """
    Main function to process and qualify potential founders from all JSON files
    """
    print("=== STEP 3B: Qualifying Potential Founders ===")
    
    INPUT_DIRECTORY = r'data\processed\pdl_employees'
    OUTPUT_FILE = r'data\processed\potential_founders.json'
    min_score = 4.0
    
    # Check if input directory exists
    if not os.path.exists(INPUT_DIRECTORY):
        raise FileNotFoundError(f"Input directory not found: {INPUT_DIRECTORY}")
    
    # Get all JSON files from the directory
    # TO THIS:
    jsonl_files = [
        os.path.join(INPUT_DIRECTORY, filename)
        for filename in os.listdir(INPUT_DIRECTORY)
        if filename.endswith('.jsonl') and os.path.isfile(os.path.join(INPUT_DIRECTORY, filename))
    ]

    if not jsonl_files:
        raise ValueError(f"No JSONL files found in {INPUT_DIRECTORY}")
    
    print(f"Found {len(jsonl_files)} JSON files to process:")

    # Load all processed employee data
    all_processed_employees = []
    
    for file_path in jsonl_files:
        print(f"\nLoading employees from {os.path.basename(file_path)}...")
        
        try:
            # TO THIS:
            with open(file_path, 'r', encoding='utf-8') as f:
                file_employees = []
                for line_num, line in enumerate(f, 1):
                    try:
                        if line.strip():
                            employee = json.loads(line.strip())
                            file_employees.append(employee)
                    except json.JSONDecodeError as e:
                        print(f"    Warning: Skipping line {line_num}: {e}")
                        continue
            
            # Handle both list and single object formats
            if isinstance(file_employees, list):
                all_processed_employees.extend(file_employees)
                print(f"  Loaded {len(file_employees)} employees")
            elif isinstance(file_employees, dict):
                all_processed_employees.append(file_employees)
                print(f"  Loaded 1 employee")
            else:
                print(f"  Warning: Unexpected data format in {file_path}")
                
        except json.JSONDecodeError as e:
            print(f"  Error: Failed to parse JSON in {file_path}: {e}")
            continue
        except Exception as e:
            print(f"  Error: Failed to load {file_path}: {e}")
            continue
    
    if not all_processed_employees:
        raise ValueError("No valid employee data found in any files")
    
    print(f"\nTotal employees loaded: {len(all_processed_employees)}")
    
    # Qualify employees as potential founders
    print(f"Qualifying employees with minimum score of {min_score}...")
    qualified_founders = qualify_potential_founders(all_processed_employees, min_score)
    
    # Sort by score (highest first) before printing
    qualified_founders.sort(key=lambda x: x['founder_score'], reverse=True)

    # Create output directory if it doesn't exist
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    
    # Save results
    print(f"Saving {len(qualified_founders)} qualified founders to {OUTPUT_FILE}")
    with open(OUTPUT_FILE, "w", encoding="utf-8") as out:
        json.dump(qualified_founders, out, indent=2, ensure_ascii=False)
    
    # Print summary statistics
    print(f"\n=== FOUNDER QUALIFICATION SUMMARY ===")
    print(f"JSON files processed: {len(jsonl_files)}")
    print(f"Total employees analyzed: {len(all_processed_employees)}")
    print(f"Qualified founders: {len(qualified_founders)}")
    print(f"Qualification rate: {len(qualified_founders)/len(all_processed_employees)*100:.1f}%")
    
    # Print score distribution
    if qualified_founders:
        scores = [founder['founder_score'] for founder in qualified_founders]
        print(f"Score range: {min(scores):.1f} - {max(scores):.1f}")
        print(f"Average score: {sum(scores)/len(scores):.1f}")
    
    # Print top 10 for review
    print(f"\nTop 10 Qualified Potential Founders:")
    for i, founder in enumerate(qualified_founders[:10], 1):
        print(f"{i}. {founder.get('full_name', 'Unknown')} (Score: {founder['founder_score']})")
        
        # Show departure info if available
        departure = founder.get('last_big_tech_departure')
        if departure and isinstance(departure, dict):
            company = departure.get('company', 'Unknown')
            date = departure.get('departure_date', 'Unknown')
            print(f"   Left: {company} ({date})")
        
        # Show current role
        current_role = founder.get('last_known_role', {})
        if current_role:
            title = current_role.get('title', 'Unknown')
            company = current_role.get('company', 'Unknown')
            print(f"   Current: {title} at {company}")
        
        # Show reasons
        reasons = founder.get('qualification_reasons', [])
        if reasons:
            print(f"   Reasons: {reasons[:2]}")
        print()
    
    return qualified_founders

if __name__ == "__main__":

    # Run main processing
    qualified_founders = process_potential_founders()