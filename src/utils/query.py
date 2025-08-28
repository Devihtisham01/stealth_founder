from config.job_roles import AI_ML_ROLES, AI_ML_SUBROLES, EXCLUDE_SUBROLES
from config.companies import ONLY_AI_TECH

def get_ai_ml_founder_query(company):
    return {
        "query": {
            "bool": {
                "must": [
                    # { "terms": { "experience.company.name": AI_FOCUSED_BIG_TECH } }
                    { "term": { "experience.company.name": company } }
                ],
                "should": [
                    # High-value subroles (most reliable filter)
                    { "terms": { "experience.title.sub_role": AI_ML_SUBROLES}},
                    
                    # High-value roles (broader but still relevant)
                    { "terms": { "experience.title.role": AI_ML_ROLES}},
                    
                    # Anyone from AI-first companies (catch recent departures)
                    { "terms": { "experience.company.name": ONLY_AI_TECH}}
                ],
                
                # Exclude obvious non-founders
                "must_not": [
                    { "terms": { "experience.title.sub_role": EXCLUDE_SUBROLES}}
                ]
            }
        }
    }