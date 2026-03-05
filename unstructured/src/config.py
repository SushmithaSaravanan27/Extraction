import os
from dotenv import load_dotenv

# Load variables from .env if present (project root)
load_dotenv()

import os
from dotenv import load_dotenv

# Load variables from .env if present (project root)
load_dotenv()


def get_api_key() -> str:
    """
    Returns the Unstructured.io API key from the environment variable UNSTRUCTURED_API_KEY.
    Raises a clear error if it's missing.
    """
    api_key = os.getenv("UNSTRUCTURED_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "UNSTRUCTURED_API_KEY is not set. "
            "Create a .env file (based on .env.example) in the project root and set your key."
        )
    return api_key