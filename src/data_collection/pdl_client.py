from peopledatalabs import PDLPY
import os
from dotenv import load_dotenv

def get_pdl_client():
    load_dotenv()
    API_KEY = os.getenv("API_KEY")

    # Create a client, specifying your API key
    return PDLPY(
        api_key=API_KEY,
    )

def get_states():
    output_states = []
    with open("./scrapdog/states.txt") as file:
        states = file.readlines()
        return [state.strip() for state in states if state.strip()]