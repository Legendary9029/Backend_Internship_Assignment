# full_flow.py
import requests, time, sys
from datetime import datetime

BASE = "http://127.0.0.1:8000"
# --- CHANGE THESE VALUES AS NEEDED ---
ORG_NAME = "acme"
ADMIN_EMAIL = "admin@acme.com"
ADMIN_PASSWORD = "secret123"
# ------------------------------------

def create_org(org_name, email, password):
    payload = {"organization_name": org_name, "email": email, "password": password}
    r = requests.post(f"{BASE}/org/create", json=payload)
    return r

def admin_login(email, password):
    r = requests.post(f"{BASE}/admin/login", json={"email": email, "password": password})
    return r

def delete_org(org_name, token):
    headers = {"Authorization": f"Bearer {token}"}
    r = requests.delete(f"{BASE}/org/delete?organization_name={org_name}", headers=headers)
    return r

def get_org(org_name):
    r = requests.get(f"{BASE}/org/get?organization_name={org_name}")
    return r

def now_suffix():
    return datetime.utcnow().strftime("%Y%m%d%H%M%S")

def safe_flow():
    print("STEP 1 — Try creating org:", ORG_NAME)
    r = create_org(ORG_NAME, ADMIN_EMAIL, ADMIN_PASSWORD)
    print("create:", r.status_code, r.text)
    if r.status_code == 200:
        print("Org created successfully.")
        return ORG_NAME
    # handle existing org
    if r.status_code == 400 and isinstance(r.json(), dict) and "Organization already exists" in str(r.json().get("detail", "")):
        print("Org already exists. Attempting to login with provided credentials to delete and recreate...")
        login = admin_login(ADMIN_EMAIL, ADMIN_PASSWORD)
        print("login:", login.status_code, login.text)
        if login.status_code == 200:
            token = login.json().get("access_token")
            print("Authenticated — deleting existing org:", ORG_NAME)
            d = delete_org(ORG_NAME, token)
            print("delete:", d.status_code, d.text)
            if d.status_code == 200:
                print("Deleted existing org. Recreating...")
                time.sleep(0.2)
                r2 = create_org(ORG_NAME, ADMIN_EMAIL, ADMIN_PASSWORD)
                print("re-create:", r2.status_code, r2.text)
                if r2.status_code == 200:
                    return ORG_NAME
                else:
                    print("Recreate failed; falling back to timestamped org name.")
            else:
                print("Delete failed; falling back to timestamped org name.")
        else:
            print("Login failed — can't delete existing org (probably password mismatch).")

        # fallback: create with timestamp suffix
        new_name = f"{ORG_NAME}-{now_suffix()}"
        print("Trying to create a fresh org instead:", new_name)
        r3 = create_org(new_name, ADMIN_EMAIL, ADMIN_PASSWORD)
        print("create new:", r3.status_code, r3.text)
        if r3.status_code == 200:
            return new_name
        else:
            print("Failed to create fallback org. Exiting.")
            sys.exit(1)
    else:
        print("Create failed with unexpected response. Exiting.")
        sys.exit(1)

def final_checks(org_name):
    print("\nSTEP 2 — Login to get JWT")
    login = admin_login(ADMIN_EMAIL, ADMIN_PASSWORD)
    print("login:", login.status_code, login.text)
    if login.status_code != 200:
        print("Login failed — cannot show JWT. Exiting.")
        return
    token = login.json().get("access_token")
    print("\nJWT:", token)

    print("\nSTEP 3 — Get org info (public)")
    g = get_org(org_name)
    print("get:", g.status_code, g.text)

if __name__ == "__main__":
    created_org = safe_flow()
    print("\nFINAL: created/using org ->", created_org)
    final_checks(created_org)
