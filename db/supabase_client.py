"""
Supabase client provider for the CGT Multi-Agent Pipeline.
Implements a module-level singleton Supabase client using service_role credentials.
"""

import os
from dotenv import load_dotenv
from supabase import create_client, Client
from utils.logging_utils import get_logger

logger = get_logger(__name__)

# Ensure environment variables are loaded
load_dotenv()

_client_instance: Client = None

def init_client() -> Client:
    """
    Initializes the Supabase client using environment variables.
    Raises EnvironmentError if credentials are missing or invalid.
    """
    global _client_instance
    if _client_instance is not None:
        return _client_instance

    url = os.getenv("SUPABASE_URL")
    service_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

    if not url:
        logger.error("Missing SUPABASE_URL environment variable.")
        raise EnvironmentError(
            "SUPABASE_URL environment variable is missing. "
            "Please configure it in your .env file."
        )
        
    if not service_key:
        logger.error("Missing SUPABASE_SERVICE_ROLE_KEY environment variable.")
        raise EnvironmentError(
            "SUPABASE_SERVICE_ROLE_KEY environment variable is missing. "
            "Please configure it in your .env file with the service_role secret key."
        )

    try:
        logger.info(f"Connecting to Supabase at {url}...")
        _client_instance = create_client(url, service_key)
        logger.info("Supabase client successfully initialized.")
        return _client_instance
    except Exception as e:
        logger.error(f"Failed to initialize Supabase client: {str(e)}")
        raise EnvironmentError(
            f"Failed to connect to Supabase. Check your URL and credentials. "
            f"Error details: {str(e)}"
        )

def get_client() -> Client:
    """
    Exposes the shared, singleton Supabase client instance.
    """
    global _client_instance
    if _client_instance is None:
        return init_client()
    return _client_instance
