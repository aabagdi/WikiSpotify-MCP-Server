import os
from google.cloud import secretmanager

def get_secret(secret_id: str) -> str:
    """
    Retrieve secrets from Google Secret Manager or local environment variables.

    First checks local environment variables for the secret, and 
    if not found, retrieves it from Google Cloud Secret Manager.

    Args:
        secret_id: The name/identifier of the secret to retrieve

    Returns:
        The secret value as a UTF-8 decoded string

    Raises:
        ValueError: If GOOGLE_CLOUD_PROJECT environment variable is not set when accessing Secret Manager
    """
    
    local_value = os.environ.get(secret_id)
    if local_value:
        return local_value

    project_id = os.environ.get("GOOGLE_CLOUD_PROJECT")
    if not project_id:
        raise ValueError("GOOGLE_CLOUD_PROJECT environment variable not set")

    client = secretmanager.SecretManagerServiceClient()
    name = f"projects/{project_id}/secrets/{secret_id}/versions/latest"

    response = client.access_secret_version(request={"name": name})

    return response.payload.data.decode("UTF-8")