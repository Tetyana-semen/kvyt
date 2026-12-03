from helpers import cancel_booking, find_free_seat, new_user, seat_state


def test_purchase_one_seat():
  client = new_user()
  booking_id = None
  try:
    # Подія → сеанс → вільне місце
    session_id, seat = find_free_seat(client)

    # Бронь
    r = client.post(
        "/bookings", json={"session_id": session_id, "seat_ids": [seat["id"]]}
    )
    if r.status_code == 201:
      booking_id = r.json()["id"]
    assert r.status_code == 201
    booking = r.json()
    assert booking["status"] == "HELD"
    assert booking["total_uah"] == seat["price_uah"]

    # Підтвердження
    r = client.post(f"/bookings/{booking_id}/confirm")
    assert r.status_code == 200
    confirmed = r.json()
    assert confirmed["status"] == "CONFIRMED"
    assert confirmed["total_uah"] == seat["price_uah"],
    f"trace_id: {r.headers.get('X-Trace-Id')}"

    # Бронь у моєму списку
    r = client.get("/bookings")
    assert r.status_code == 200
    data = r.json()
    listing = data if isinstance(data, list) else data["items"]
    assert booking_id in [b["id"] for b in listing]

    # Місце продане
    assert seat_state(client, session_id, seat["id"]) == "sold"
  finally:
    if booking_id:
      cancel_booking(client, booking_id)
    client.close()


def test_booking_conflict():
  first = new_user()
  second = new_user()
  first_booking_id = None
  second_booking_id = None
  try:
    session_id, seat = find_free_seat(first)
    payload = {"session_id": session_id, "seat_ids": [seat["id"]]}

    # Перший покупець бронює місце
    r = first.post("/bookings", json=payload)
    if r.status_code == 201:
      first_booking_id = r.json()["id"]
    assert r.status_code == 201

    # Другий бронює те саме → 409
    r = second.post("/bookings", json=payload)
    assert r.status_code == 409
    assert r.json()["error"]["code"] == "seat_already_held"
  finally:
    if second_booking_id:
      cancel_booking(second, second_booking_id)
    if first_booking_id:
      cancel_booking(first, first_booking_id)
    first.close()
    second.close()
