import os
import uuid

import httpx

BASE_URL = os.environ.get("KVYT_BASE_URL", "http://localhost:8080/api/v1")


def new_user():
  email = f"test+{uuid.uuid4().hex[:12]}@kvyt.local"
  password = f"Pw-{uuid.uuid4().hex}-Aa1!"
  client = httpx.Client(base_url=BASE_URL, timeout=10)

  r = client.post(
      "/auth/register",
      json={"email": email, "password": password, "full_name": "Test User"},
  )
  assert r.status_code in (200, 201), f"register: {r.status_code} {r.text}"

  token = r.json().get("access_token")
  if token is None:
    r = client.post("/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, f"login: {r.status_code} {r.text}"
    token = r.json()["access_token"]

  client.headers["Authorization"] = "Bearer " + token
  return client


def find_free_seat(client):
  events = client.get("/events").json()["items"]
  for event in events:
    sessions = client.get(f"/events/{event['id']}/sessions").json()
    for session in sessions:
      seats = client.get(f"/sessions/{session['id']}/seats").json()["seats"]
      for seat in seats:
        if seat["state"] == "available":
          return session["id"], seat
  raise AssertionError("У жодному сеансі немає вільних місць")


def seat_state(client, session_id, seat_id):
  seats = client.get(f"/sessions/{session_id}/seats").json()["seats"]
  return next(s for s in seats if s["id"] == seat_id)["state"]


def cancel_booking(client, booking_id):
  try:
    return client.post(f"/bookings/{booking_id}/cancel")
  except httpx.HTTPError:
    return None