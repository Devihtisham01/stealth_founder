from fuzzywuzzy import fuzz
from fuzzywuzzy import process
import pandas as pd
from metaphone import doublemetaphone

results = []

# List of common names to deprioritize or raise match threshold for
common_names = {"john smith", "robert johnson", "chris lee"}


# Build matching engine
def match_score(emp, owner):
    emp_name = emp["name"]
    owner_name = owner["name"]
    norm_emp = normalize_name(emp_name)
    norm_owner = normalize_name(owner_name)

    # Fuzzy match score , direct name matching
    fuzzy_score = fuzz.token_sort_ratio(norm_emp, norm_owner)

    # Phonetic match e.g. "Steven" & "Stephen" matching by sound
    emp_phonetic = doublemetaphone(norm_emp)
    owner_phonetic = doublemetaphone(norm_owner)

    phonetic_match = (emp_phonetic[0] == owner_phonetic[0]) or (emp_phonetic[1] and emp_phonetic[1] == owner_phonetic[1])

    # Boost score if phonetic match
    if phonetic_match:
        fuzzy_score += 20

    # Penalize if common name
    if norm_emp == norm_owner and norm_emp in common_names:
        fuzzy_score -= 15

    # Boost score if state match
    if emp["state"] == owner["state"]:
        fuzzy_score += 10

    # Ignore low match
    if fuzzy_score < 50:
        return 0
    
    return min(fuzzy_score, 100)        

for emp in employees:
    for owner in registrants:
        emp_name = emp["name"]
        owner_name = owner["name"]
        score = match_score(emp, owner)
        if score > 0:
            results.append({
                "employee_full_name": emp_name,
                "llc_owner_full_name": owner_name,
                "llc_entity_name": owner["company"],
                "match_score": score
            })

# Convert to DataFrame for better readability
df_matches = pd.DataFrame(results)
df_matches = df_matches.sort_values(by="match_score", ascending=False)
df_matches.to_csv("matching_output.csv", index=False)

