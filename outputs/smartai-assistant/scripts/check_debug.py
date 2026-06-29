import requests
r = requests.get('http://127.0.0.1:5000/api/debug/firebase')
print(r.status_code)
print(r.headers.get('Content-Type'))
print(r.text[:800])
