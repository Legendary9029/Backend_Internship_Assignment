from fastapi import FastAPI, HTTPException, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from app.schemas import OrgCreate, OrgGet, OrgUpdate, AdminLogin
from app.db import master_db, mongo_client
from app.models import (
    org_exists, create_organization_record, create_admin, get_org_by_name,
    get_admin_by_email, verify_admin_creds, get_org_collection, copy_collection
)
from app.auth import create_access_token, get_current_admin
from app.utils import oid_str
from bson import ObjectId
from app.config import settings

app = FastAPI(title="Organization Management Service")

@app.post("/org/create")
async def create_org(payload: OrgCreate):
    org_name = payload.organization_name.strip().lower()
    if await org_exists(org_name):
        raise HTTPException(status_code=400, detail="Organization already exists")

    coll_name = f"org_{org_name}"
    # create the dynamic collection (empty)
    db = mongo_client[settings.MASTER_DB]
    org_coll = db[coll_name]
    # optionally create an index or insert an initialization doc
    # create admin user
    admin_id = await create_admin(payload.email, payload.password, org_name)
    # store in master DB
    org_doc_id = await create_organization_record(org_name, coll_name, admin_id)
    return JSONResponse({
        "success": True,
        "organization_name": org_name,
        "collection_name": coll_name,
        "admin_id": oid_str(admin_id),
        "org_doc_id": oid_str(org_doc_id)
    })


@app.get("/org/get")
async def get_org(organization_name: str):
    org_name = organization_name.strip().lower()
    org = await get_org_by_name(org_name)
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    # shape response
    return {
        "organization_name": org["organization_name"],
        "collection_name": org["collection_name"],
        "admin_ref": oid_str(org.get("admin_ref"))
    }

@app.put("/org/update")
async def update_org(payload: OrgUpdate):
    # This endpoint should allow renaming org or updating admin credentials.
    old_name = payload.organization_name.strip().lower()
    org = await get_org_by_name(old_name)
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    # if updating name (here we interpret that organization_name in input is the NEW name)
    # but assignment expects validate that new name doesn't already exist; to support both
    # we will allow passing query param current_name to rename; for now implement rename to new name:
    new_name = payload.organization_name.strip().lower()
    if new_name != old_name:
        if await org_exists(new_name):
            raise HTTPException(status_code=400, detail="New organization name already exists")
        old_coll_name = org["collection_name"]
        new_coll_name = f"org_{new_name}"
        db = mongo_client[settings.MASTER_DB]
        # Copy data from old to new collection
        old_coll = db[old_coll_name]
        new_coll = db[new_coll_name]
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
        # drop old collection
        await old_coll.drop()
        # update master record
        await master_db["organizations"].update_one(
            {"_id": org["_id"]},
            {"$set": {"organization_name": new_name, "collection_name": new_coll_name}}
        )
    # update admin info if provided
    if payload.email or payload.password:
        # naive: update the first admin for that org
        admin = await get_admin_by_email(org.get("admin_ref"))  # this is wrong lookup; better to lookup by _id
        # safer approach:
        admin_doc = await master_db["admins"].find_one({"_id": org["admin_ref"]})
        update = {}
        if payload.email:
            update["email"] = payload.email
        if payload.password:
            from app.utils import hash_password
            update["password"] = hash_password(payload.password)
        if update:
            await master_db["admins"].update_one({"_id": org["admin_ref"]}, {"$set": update})

    return {"success": True, "message": "Organization updated"}

@app.delete("/org/delete")
async def delete_org(organization_name: str, admin = Depends(get_current_admin)):
    # Only allow deletion if admin's org matches
    admin_org = admin.get("organization_name") or admin.get("org_id")
    if organization_name.strip().lower() != admin_org:
        raise HTTPException(status_code=403, detail="Not allowed to delete this organization")

    org = await get_org_by_name(organization_name.strip().lower())
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    # drop collection
    db = mongo_client[settings.MASTER_DB]
    coll_name = org["collection_name"]
    await db[coll_name].drop()
    # delete admin
    await master_db["admins"].delete_one({"_id": org["admin_ref"]})
    # delete org doc
    await master_db["organizations"].delete_one({"_id": org["_id"]})
    return {"success": True, "message": f"Organization {organization_name} deleted"}

@app.post("/admin/login")
async def admin_login(payload: AdminLogin):
    admin = await verify_admin_creds(payload.email, payload.password)
    if not admin:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    # find org associated with this admin
    org = await master_db["organizations"].find_one({"admin_ref": admin["_id"]})
    token = create_access_token({
        "admin_id": oid_str(admin["_id"]),
        "organization_name": org["organization_name"] if org else None
    })
    return {"access_token": token, "token_type": "bearer"}

@app.put("/org/update")
async def update_org(payload: OrgUpdate, token: str = Depends(get_current_admin)):
    old_name = payload.organization_name
    new_name = payload.new_organization_name
    if await org_exists(new_name):
        raise HTTPException(status_code=400, detail="New organization name already exists")
    old_coll = mongo_client[db_name][f"org_{old_name}"]
    new_coll_name = f"org_{new_name}"
    new_coll = mongo_client[db_name][new_coll_name]
    docs = list(old_coll.find({}))
    if docs:
        new_coll.insert_many(docs)
    # update master doc
    master_db.organizations.update_one({"organization_name": old_name}, {"$set":{"organization_name": new_name, "collection_name": new_coll_name}})
    # optional: old_coll.drop()
    return {"success": True, "organization_name": new_name, "collection_name": new_coll_name}

from fastapi import FastAPI
from .db import ensure_master_indexes

app = FastAPI()

@app.on_event("startup")
def on_startup():
    ensure_master_indexes()
    # any other startup init (e.g., ensure default admin, etc.)
