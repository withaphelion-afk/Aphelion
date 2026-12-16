"""On Lambda, app settings live in one Secrets Manager JSON (APP_SECRET_ID) instead of a .env file.
Loaded into os.environ before settings are read; real env vars win. No-op anywhere else."""
import json, os


def load():
    sid = os.environ.get("APP_SECRET_ID")
    if not sid or os.environ.get("_APP_SECRETS_LOADED"):
        return
    import boto3
    val = boto3.client("secretsmanager").get_secret_value(SecretId=sid)["SecretString"]
    for k, v in json.loads(val or "{}").items():
        os.environ.setdefault(k, str(v))
    os.environ["_APP_SECRETS_LOADED"] = "1"
