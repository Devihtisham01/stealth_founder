import json
import os

def calculate_startup_tech_score(company):
    """
    Score company based on tech startup indicators (0-10 scale)
    Using exact PDL industry classifications
    """
    score = 0
    
    # 1. Industry indicators (0-3 points) - Based on exact PDL industry list
    industry = company.get('industry', '').lower().strip()
    
    # High tech relevance (3 points)
    high_tech_industries = [
        'computer software',
        'computer hardware', 
        'computer networking',
        'computer & network security',
        'computer games',
        'internet',
        'information technology and services',
        'information services',
        'semiconductors',
        'nanotechnology',
        'biotechnology',
        'telecommunications',
        'wireless'
    ]
    
    # Medium tech relevance (2 points)
    medium_tech_industries = [
        'e-learning',
        'online media',
        'media production',
        'consumer electronics',
        'electrical/electronic manufacturing',
        'research',
        'medical devices',
        'defense & space',
        'aviation & aerospace',
        'industrial automation'
    ]
    
    # Low tech relevance (1 point) - Adjacent industries
    low_tech_industries = [
        'marketing and advertising',
        'management consulting',
        'financial services',
        'investment banking',
        'investment management',
        'venture capital & private equity',
        'design',
        'graphic design',
        'broadcasting media',
        'publishing'
    ]
    
    if industry in high_tech_industries:
        score += 3
    elif industry in medium_tech_industries:
        score += 2
    elif industry in low_tech_industries:
        score += 1
    
    # 2. Company description/summary indicators (0-2 points)
    summary = company.get('summary', '').lower()
    tech_keywords = [
        'artificial intelligence', 'ai', 'machine learning', 'ml', 'data science',
        'software', 'platform', 'api', 'saas', 'app', 'digital',
        'algorithm', 'automation', 'cloud', 'analytics', 'blockchain',
        'deep learning', 'neural network', 'computer vision', 'nlp',
        'fintech', 'healthtech', 'edtech', 'proptech', 'insurtech'
    ]
    
    keyword_matches = sum(1 for keyword in tech_keywords if keyword in summary)
    if keyword_matches >= 4:
        score += 2
    elif keyword_matches >= 2:
        score += 1
    
    # 3. Recent founding (0-2 points)
    founded = company.get('founded')
    if founded:
        if founded >= 2025:
            score += 2
        elif founded >= 2023:
            score += 1.5
        elif founded >= 2022:
            score += 1
    
    # 4. Small team size (0-1 point)
    size = company.get('size', '')
    employee_count = company.get('employee_count', 0)
    
    if size == '1-10' or employee_count <= 10:
        score += 1
    elif size == '11-50' or employee_count <= 50:
        score += 0.5
    
    # 5. Tech hub location (0-1 point)
    location = company.get('location') or {}
    region = (location.get('region') or '').lower()
    locality = (location.get('locality') or '').lower()
    
    # Major tech hubs
    tier1_regions = ['california', 'washington']
    tier1_cities = [
        'san francisco', 'palo alto', 'mountain view', 'menlo park', 
        'redwood city', 'cupertino', 'santa clara', 'sunnyvale',
        'seattle', 'bellevue'
    ]
    
    # Secondary tech hubs  
    tier2_regions = ['new york', 'texas', 'massachusetts']
    tier2_cities = [
        'new york', 'brooklyn', 'austin', 'dallas', 'houston',
        'boston', 'cambridge', 'denver', 'los angeles', 'san diego'
    ]
    
    if region in tier1_regions or locality in tier1_cities:
        score += 1
    elif region in tier2_regions or locality in tier2_cities:
        score += 0.5
    
    # 6. Tech-oriented website domain (0-0.5 points)
    website = company.get('website')
    if website and isinstance(website, str) and website.strip():
        website_clean = website.lower().strip()
        tech_domains = ['.ai', '.io', '.tech', '.dev', '.ml', '.app']
        if any(domain in website_clean for domain in tech_domains):
            score += 0.5
    
    return round(score, 1)

def get_qualification_reasons(company):
    """
    Return list of reasons why company qualified as tech startup
    """
    reasons = []
    
    # Industry reason
    industry = company.get('industry', '').lower().strip()
    high_tech_industries = [
        'computer software', 'computer hardware', 'computer networking',
        'computer & network security', 'computer games', 'internet',
        'information technology and services', 'information services',
        'semiconductors', 'nanotechnology', 'biotechnology',
        'telecommunications', 'wireless'
    ]
    
    if industry in high_tech_industries:
        reasons.append(f"High-tech industry: {company.get('industry')}")
    elif industry in ['e-learning', 'online media', 'consumer electronics', 'research']:
        reasons.append(f"Tech-adjacent industry: {company.get('industry')}")
    
    # Founding year
    founded = company.get('founded')
    if founded and founded >= 2022:
        reasons.append(f"Recently founded: {founded}")
    
    # Size
    size = company.get('size', '')
    employee_count = company.get('employee_count', 0)
    if size in ['1-10', '11-50'] or employee_count <= 50:
        reasons.append(f"Startup size: {size} ({employee_count} employees)")
    
    # Tech keywords in description
    summary = company.get('summary', '').lower()
    tech_keywords_found = []
    for keyword in ['ai', 'software', 'platform', 'saas', 'machine learning', 'data', 'digital']:
        if keyword in summary:
            tech_keywords_found.append(keyword)
    
    if tech_keywords_found:
        reasons.append(f"Tech keywords: {', '.join(tech_keywords_found[:3])}")
    
    # Location
    location = company.get('location') or {}
    region = (location.get('region') or '').lower()
    locality = (location.get('locality') or '').lower()
    
    tech_locations = [
        'california', 'san francisco', 'palo alto', 'seattle', 
        'new york', 'austin', 'boston'
    ]
    
    if any(loc in region or loc in locality for loc in tech_locations):
    # Format location string safely
        region_display = location.get('region') or ''
        locality_display = location.get('locality') or ''
        location_str = f"{locality_display}, {region_display}".strip(', ')
        reasons.append(f"Tech hub location: {location_str}")
    
    return reasons

def qualify_tech_startups(company_records, min_score=3.0):
    """
    Filter companies to identify potential tech startups
    
    Args:
        company_records: List of company records from PDL
        min_score: Minimum score threshold (default 3.0)
    """
    tech_startups = []
    
    print(f"Analyzing {len(company_records)} companies for tech startup potential...")
    
    score_distribution = {'0-1': 0, '1-2': 0, '2-3': 0, '3-4': 0, '4-5': 0, '5+': 0}
    
    for company in company_records:
        score = calculate_startup_tech_score(company)
        
        # Track score distribution for analysis
        if score < 1:
            score_distribution['0-1'] += 1
        elif score < 2:
            score_distribution['1-2'] += 1
        elif score < 3:
            score_distribution['2-3'] += 1
        elif score < 4:
            score_distribution['3-4'] += 1
        elif score < 5:
            score_distribution['4-5'] += 1
        else:
            score_distribution['5+'] += 1
        
        if score >= min_score:
            company_copy = company.copy()
            company_copy['tech_score'] = score
            company_copy['qualification_reasons'] = get_qualification_reasons(company)
            tech_startups.append(company_copy)
    
    # Print analysis
    print(f"\\nScore Distribution:")
    for range_key, count in score_distribution.items():
        print(f"  {range_key}: {count} companies")
    
    print(f"\\n✅ Qualified {len(tech_startups)} companies as potential tech startups (score >= {min_score})")
    
    return tech_startups

def process_potential_tech_startups():
    """
    Main function to process and qualify tech startups
    """
    print("=== STEP 3A: Qualifying Potential Tech Startups ===")
    
    INPUT_DIRECTORY = 'data/raw/pdl_companies'
    OUTPUT_FILE = 'data/processed/qualified_startups.json'
    min_score = 3.0
    
    # Get all company files
    company_files = [
        os.path.join(INPUT_DIRECTORY, filename)
        for filename in os.listdir(INPUT_DIRECTORY)
        if os.path.isfile(os.path.join(INPUT_DIRECTORY, filename)) and filename.endswith('.jsonl')
    ]
    
    print(f"Found {len(company_files)} company files to process")
    
    # Load all company data
    all_companies = []
    for file_path in company_files:
        print(f"Loading companies from {os.path.basename(file_path)}...")
        with open(file_path, 'r', encoding='utf-8') as f:
            file_companies = []
            for line in f:
                try:
                    company = json.loads(line.strip())
                    file_companies.append(company)
                except json.JSONDecodeError as e:
                    print(f"Warning: Skipping invalid JSON line in {file_path}: {e}")
                    continue
            
            all_companies.extend(file_companies)
            print(f"  Loaded {len(file_companies)} companies")
    
    print(f"Total companies loaded: {len(all_companies)}")
    
    # Qualify all companies at once
    qualified_startups = qualify_tech_startups(all_companies, min_score)
    
    # Sort by score (highest first)
    qualified_startups.sort(key=lambda x: x['tech_score'], reverse=True)
    
    # Save results (use 'w' mode to overwrite, not append)
    print(f"Saving {len(qualified_startups)} qualified startups to {OUTPUT_FILE}")
    with open(OUTPUT_FILE, "w", encoding="utf-8") as out:
        json.dump(qualified_startups, out, indent=2, ensure_ascii=False)
    
    # Print summary statistics
    print(f"\\n=== QUALIFICATION SUMMARY ===")
    print(f"Total companies analyzed: {len(all_companies)}")
    print(f"Qualified startups: {len(qualified_startups)}")
    print(f"Qualification rate: {len(qualified_startups)/len(all_companies)*100:.1f}%")
    
    # Print top 10 for review
    print(f"\\nTop 10 Qualified Tech Startups:")
    for i, startup in enumerate(qualified_startups[:10], 1):
        print(f"{i}. {startup['name']} (Score: {startup['tech_score']})")
        print(f"   Industry: {startup.get('industry', 'N/A')}")
        reasons = startup.get('qualification_reasons', [])
        print(f"   Reasons: {reasons[:2] if len(reasons) >= 2 else reasons}")
        print()
    
    return qualified_startups

if __name__ == "__main__":

    qualified_startups = process_potential_tech_startups()