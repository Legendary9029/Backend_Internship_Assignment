from motor.motor_asyncio import AsyncIOMotorClient
from .config import settings

client = AsyncIOMotorClient(settings.MONGO_URI)
master_db = client[settings.MASTER_DB]
# after you have `master_db = mongo_client[settings.MASTER_DB]`
# ensure unique email index on startup
try:
    master_db.admins.create_index("email", unique=True)
except Exception as e:
    # log or ignore if index exists
    print("index create:", e)

# we'll use other DBs/collections via client as needed
mongo_client = client
# app/db.py (example)
from pymongo.errors import OperationFailure
from .config import settings
from .db_client import mongo_client  # adjust import to your code

def ensure_master_indexes():
    master = mongo_client[settings.MASTER_DB]
    try:
        # idempotent: will create if missing, no-op if present
        master.admins.create_index("email", unique=True)
        print("ensure_master_indexes: ensured unique index on admins.email")
    except OperationFailure as e:
        # duplicate key error or other mongo issues
        print("ensure_master_indexes: OperationFailure:", e)
    except Exception as e:
        print("ensure_master_indexes: unexpected error:", e)
