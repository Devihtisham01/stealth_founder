from pdl_client import get_pdl_client
from utils.query import get_ai_ml_founder_query, AI_FOCUSED_BIG_TECH
import json
import time

CLIENT = get_pdl_client()

# FAANG companies
# FAANG_COMPANIES = ["google", "facebook", "meta", "apple", "amazon", "netflix"]
# LEADERSHIP_LEVELS = ["cxo", "owner", "director", "vp"]

def save_batch_to_file(records, filename, mode='a'):
    """Save records to JSONL file"""
    with open(filename, mode) as out:
        for record in records:
            out.write(json.dumps(record) + "\n")

def paginated_person_search(query, total_desired, batch_size=500):
    """
    Get large dataset using pagination
    """
    all_records = []
    current_from = 0
    
    while len(all_records) < total_desired:
        print(f"Fetching batch starting from {current_from}...")
        
        params = {
            'query': query,
            'size': min(batch_size, total_desired - len(all_records)),
            'from': current_from,  # Pagination offset
            'pretty': True
        }
        
        try:
            response = CLIENT.person.search(**params).json()
        except Exception as e:
            print(f"Request error: {e}")
            break
            
        if response["status"] != 200:
            print(f"API Error: {response}")
            break
            
        batch_data = response['data']
        
        if not batch_data:  # No more results
            print("No more results available")
            break
            
        all_records.extend(batch_data)
        current_from += len(batch_data)
        
        print(f"Got {len(batch_data)} records. Total so far: {len(all_records)}")
        
        # Check if we've reached the end
        if len(batch_data) < batch_size:
            print("Reached end of available results")
            break
    
    return all_records

def get_employees_by_company(companies, per_company_limit=500):
    """
    Collect employees company by company for better distribution
    """
    all_employees = []
    BATCH_SIZE = 500
    
    for company in companies:

        output_file = f"./data/raw/pdl_employees/{company}_employees.jsonl"
        ES_QUERY = get_ai_ml_founder_query(company)

        company_employees = paginated_person_search(
            ES_QUERY, 
            per_company_limit, 
            BATCH_SIZE
        )
            
        
        # Save to file
        if company_employees:
            save_batch_to_file(company_employees, output_file, mode='a')

            all_employees.extend(company_employees)
            
        print(f"Collected {len(company_employees)} employees from {company}")
        time.sleep(1)  # Rate limiting between companies
    
    return all_employees

example_companies = ["facebook", "microsoft", "nvidia"]
# all_employees = get_employees_by_company(AI_FOCUSED_BIG_TECH, per_company_limit=3)
all_employees = get_employees_by_company(example_companies, per_company_limit=3)