import json
from pdl_client import get_pdl_client, get_states
import time

CLIENT = get_pdl_client()
states = get_states()

QUERY = "SELECT * FROM company WHERE employee_count <= 50 AND size IN ('1-10', '11-50') AND location.region = '{}' AND founded >= 2022;"

def fetch_state_wise_data(states, max_number=500, page_size=100, pause=0.3):
    """
    Fetch at least `max_number` records per state (or until no more results).
    Appends each page of results to ./scrapdog/{state}.jsonl.
    """
    for state in states:
        print(f"Fetching for state: {state}")
        offset = 0
        fetched = 0

        out_path = f"./data/raw/pdl_companies/{state}.jsonl"

        while fetched < max_number:
            PARAMS = {
                "sql": QUERY.format(state),
                "size": page_size,
                "from": offset
            }

            try:
                response = CLIENT.company.search(**PARAMS).json()
            except Exception as e:
                print(f"Request error for {state} at offset {offset}: {e}")
                break

            # check expected wrapper
            if response.get("status") != 200:
                print(f"PDL returned non-200 status for {state} at offset {offset}: {response}")
                break

            data = response.get("data", []) or []
            total_available = response.get("total", None)

            if not data:
                print(f"No more results for {state} at offset {offset}. Stopping.")
                break

            # append page results to file
            with open(out_path, "a", encoding="utf-8") as out:
                for record in data:
                    out.write(json.dumps(record) + "\n")

            fetched += len(data)
            offset += len(data)  # advance by number of records returned

            print(f"  - Fetched {len(data)} records (offset now {offset}). Total fetched: {fetched}{' / ' + str(total_available) if total_available is not None else ''}")

            # if we've retrieved everything available, stop early
            if total_available is not None and offset >= total_available:
                print(f"Reached total available ({total_available}) for {state}.")
                break

            time.sleep(pause)

        print(f"Finished {state}. Total records appended: {fetched}")

# Example usage
if __name__ == "__main__":
    fetch_state_wise_data(states, max_number=10, page_size=10, pause=1)