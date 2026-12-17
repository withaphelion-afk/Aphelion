"""Single-owner email + password sign-in, used instead of Clerk for now.

The password is never stored: OWNER_PASSWORD_HASH holds
`pbkdf2_sha256$<iterations>$<salt hex>$<hash hex>` (make it with
`python3 backend/utils/owner_login.py`, or scripts/secrets.sh owner).
Only OWNER_EMAIL can sign in; nobody can sign up.
"""
import getpass, hashlib, hmac, secrets, sys

ALGO, ITERATIONS = "pbkdf2_sha256", 310_000


def hash_password(password: str, iterations: int = ITERATIONS) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iterations)
    return f"{ALGO}${iterations}${salt.hex()}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, iters, salt, want = stored.split("$")
        if algo != ALGO:
            return False
        got = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(iters))
        return hmac.compare_digest(got.hex(), want)
    except (ValueError, TypeError):
        return False


def configured(settings) -> bool:
    return bool((settings.owner_email or "").strip() and (settings.owner_password_hash or "").startswith(ALGO + "$"))


if __name__ == "__main__":
    pw = getpass.getpass("Owner password: ")
    if len(pw) < 10 or pw != getpass.getpass("Again: "):
        sys.exit("Passwords must match and be at least 10 characters.")
    print(hash_password(pw))
