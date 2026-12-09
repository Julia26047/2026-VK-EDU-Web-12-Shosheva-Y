import base64, hashlib, hmac, json, time, requests
from django.conf import settings

def _b64url(d): return base64.urlsafe_b64encode(d).rstrip(b'=').decode()

def generate_connection_token(user_id):
    h = _b64url(json.dumps({"alg":"HS256","typ":"JWT"}).encode())
    p = _b64url(json.dumps({"sub":str(user_id),"exp":int(time.time())+86400}).encode())
    s = _b64url(hmac.new(settings.CENTRIFUGO_SECRET.encode(), f"{h}.{p}".encode(), hashlib.sha256).digest())
    return f"{h}.{p}.{s}"

def publish_to_centrifugo(channel, data):
    try:
        requests.post(f"{settings.CENTRIFUGO_API_URL}/publish",
                     headers={'X-API-Key': settings.CENTRIFUGO_API_KEY, 'Content-Type':'application/json'},
                     json={'channel': channel, 'data': data}, timeout=3)
    except Exception as e:
        print(f"Centrifugo error: {e}")
