
# 🚀 Org Management Backend – Internship Assignment

FastAPI • MongoDB • JWT Authentication • Multi-Tenant Org Collections

This backend implements a lightweight **organization management system** with:

* Organization creation & deletion
* Admin registration and login
* JWT-based authentication
* Multi-tenant MongoDB design (each org gets its own collection)
* Fully Dockerized setup
* Automated test script: `full_flow.py`

---

## 📁 Project Structure

```
org-management/
│
├── app/
│   ├── main.py              # FastAPI entrypoint
│   ├── models.py            # Mongo models & helper functions
│   ├── schemas.py           # Pydantic models (request/response)
│   ├── auth.py              # JWT handling
│   ├── utils.py             # Hashing utilities
│   ├── db.py                # Mongo connection
│   ├── config.py            # Environment loading
│   ├── full_flow.py         # Automated create → login → test flow
│   └── test_create.py       # Simple API test
│
├── docker-compose.yml
├── dockerfile
├── requirements.txt
└── README.md
```

---

## ⚙️ Features

### ✔️ 1. Organization Management

* Create new organization
* Auto-create tenant collection: `org_<organization_name>`
* Delete organization
* Fetch organization info

### ✔️ 2. Admin Authentication

* Admin belongs to exactly one organization
* JWT access tokens using HS256
* Password hashing with Argon2

### ✔️ 3. MongoDB Persistence

* Master DB stores admins & organizations
* Tenant DB stores per-org collections

### ✔️ 4. Automation Script

`full_flow.py` performs:

1. Create org
2. Login admin
3. Delete org if it exists
4. Recreate
5. Fetch info

---

## 🛠️ Setup Instructions

### **1️⃣ Install dependencies (local dev)**

```bash
conda create -n org-backend python=3.10 -y
conda activate org-backend
pip install -r requirements.txt
```

### **2️⃣ Start MongoDB (local)**

Make sure MongoDB is running on:

```
mongodb://localhost:27017
```

### **3️⃣ Set environment variables**

Create `.env`:

```
MONGO_URI=mongodb://localhost:27017
MASTER_DB=master
JWT_SECRET=super_secret_key_here
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=60
```

### **4️⃣ Run the backend**

```bash
uvicorn app.main:app --reload --port 8000
```

Open API docs:
👉 [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

---

## 🐳 Running with Docker

### Start backend + Mongo + Mongo Express:

```bash
docker-compose up --build
```

### Stop:

```bash
docker-compose down
```

### Run automated API tests inside the container:

```bash
docker cp app/full_flow.py dev_backend:/app/full_flow.py
docker exec -it dev_backend python /app/full_flow.py
```

---

## 🔐 API Usage Examples

### **Create Organization**

```bash
curl -X POST "http://127.0.0.1:8000/org/create" \
-H "Content-Type: application/json" \
-d "{\"organization_name\": \"acme\", \"email\": \"admin@acme.com\", \"password\": \"secret123\"}"
```

---

### **Admin Login**

```bash
curl -X POST "http://127.0.0.1:8000/admin/login" \
-H "Content-Type: application/json" \
-d "{\"email\": \"admin@acme.com\", \"password\": \"secret123\"}"
```

---

### **Delete Organization**

```bash
curl -X DELETE "http://127.0.0.1:8000/org/delete?organization_name=acme" \
-H "Authorization: Bearer <JWT>"
```

---

### **Get Organization Info (public)**

```bash
curl "http://127.0.0.1:8000/org/get?organization_name=acme"
```

---

## 🧪 Automated Test (Full Flow)

```bash
python app/full_flow.py
```

This script automatically:

* creates org
* logs in
* deletes org (if exists)
* recreates org
* fetches info

Great for demo or QA testing.

---

## 🛡️ Error Handling

* Invalid JWT → `401 Unauthorized`
* Org already exists → `400 Bad Request`
* Admin not found → `404 Not Found`
* MongoDB unavailable → `500 Internal Server Error`

---

## 📦 Deployment (Optional)

You can deploy using:

### Free options:

* Railway.app (free Mongo plugin)
* Render.com (web service + free Mongo)
* Zeet
* Fly.io

If you want, I can prepare a deployment-ready Dockerfile + Render config.

---

## 🤝 Contributing

Pull requests welcome.
Issues welcome.
API improvements very welcome.

---

## 🏁 Final Notes

This backend fulfills all the assignment requirements:

✔ Multi-tenant org system
✔ Secure admin login
✔ JWT auth
✔ CRUD org endpoints
✔ Dockerized
✔ Automated test script
✔ Clean code & modular structure

