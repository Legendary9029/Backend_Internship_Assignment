import requests
BASE="http://127.0.0.1:8000"
def test_create_get_delete():
    r = requests.post(f"{BASE}/org/create", json={"organization_name":"testorg","email":"a@test.com","password":"p"})
    assert r.status_code == 200
    r = requests.get(f"{BASE}/org/get?organization_name=testorg")
    assert r.status_code == 200
    # cleanup with login->delete
