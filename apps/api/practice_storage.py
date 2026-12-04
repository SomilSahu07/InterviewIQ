"""Private random keys; database ownership determines access."""

import os
import uuid
from pathlib import Path


def directory():
    return Path(os.getenv("UPLOAD_DIR", "./.data/uploads"))


def blob(key):
    from azure.identity import DefaultAzureCredential
    from azure.storage.blob import BlobServiceClient

    account_url = os.environ["AZURE_STORAGE_ACCOUNT_URL"]
    service = BlobServiceClient(account_url=account_url, credential=DefaultAzureCredential())
    return service.get_blob_client(
        container=os.getenv("AZURE_STORAGE_CONTAINER", "resumes"), blob=key
    )


def save(data):
    key = uuid.uuid4().hex
    if os.getenv("STORAGE_BACKEND", "local").lower() == "azure":
        blob(key).upload_blob(data, overwrite=False)
        return "azure/" + key
    root = directory()
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    with open(os.open(root / key, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as out:
        out.write(data)
    return "local/" + key


def remove(key):
    backend, name = key.split("/", 1)
    if uuid.UUID(hex=name).hex != name:
        raise ValueError("Invalid storage key")
    if backend == "azure":
        from azure.core.exceptions import ResourceNotFoundError

        try:
            blob(name).delete_blob(delete_snapshots="include")
        except ResourceNotFoundError:
            pass
    elif backend == "local":
        (directory() / name).unlink(missing_ok=True)
