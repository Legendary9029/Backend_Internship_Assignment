# app/models.py (excerpt)
from .utils import hash_password
from fastapi import HTTPException
from .db import master_db, mongo_client
from .utils import hash_password, verify_password, oid_str
from bson import ObjectId
from typing import Optional
import asyncio

ORGS_COLL = master_db["organizations"]   # master list
ADMINS_COLL = master_db["admins"]        # admin user records

async def org_exists(name: str) -> bool:
    return await ORGS_COLL.find_one({"organization_name": name}) is not None

async def create_organization_record(org_name: str, collection_name: str, admin_id):
    doc = {
        "organization_name": org_name,
        "collection_name": collection_name,
        "admin_ref": admin_id,
        "created_at":  __import__("datetime").datetime.utcnow()
    }
    res = await ORGS_COLL.insert_one(doc)
    return res.inserted_id



async def create_admin(email: str, password: str, organization_name: str):
    try:
        hashed = hash_password(password)
    except ValueError as e:
        # convert to a clear HTTP error instead of internal 500
        raise HTTPException(status_code=400, detail=str(e))

    doc = {
        "email": email,
        "password": hashed,
        "organization_name": organization_name,
        "created_at": __import__("datetime").datetime.utcnow()
    }
    res = await ADMINS_COLL.insert_one(doc)
    return res.inserted_id


async def get_org_by_name(name: str):
    return await ORGS_COLL.find_one({"organization_name": name})

async def get_admin_by_email(email: str):
    return await ADMINS_COLL.find_one({"email": email})

async def verify_admin_creds(email: str, password: str):
    admin = await get_admin_by_email(email)
    if not admin:
        return None
    if verify_password(password, admin["password"]):
        return admin
    return None

# create dynamic collection - returns collection object
def get_org_collection(org_name: str, db_name: Optional[str] = None):
    # fallback to default DB (same mongo client); could be extended to multiple DBs
    coll_name = f"org_{org_name}"
    # For now use the same database as master (or a separate DB if required)
    db = mongo_client[settings.MASTER_DB]  # using same DB to simplify
    return db[coll_name], coll_name

async def copy_collection(old_name: str, new_name: str):
    db = mongo_client[settings.MASTER_DB]
    old_coll = db[old_name]
    new_coll = db[new_name]
    # copy docs in batches
    cursor = old_coll.find({})
    batch = []
    async for doc in cursor:
        doc.pop("_id", None)
        batch.append(doc)
        if len(batch) >= 500:
            await new_coll.insert_many(batch)
            batch = []
    if batch:
        await new_coll.insert_many(batch)
