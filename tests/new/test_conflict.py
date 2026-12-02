from helpers import cancel_booking, find_free_seat, new_user, seat_state  

def test_cannot_cancel_foreign_booking():
  owner = new_user()
  stranger = new_user()
  booking_id = None
  try:
    # Власник бронює вільне місце
    session_id, seat = find_free_seat(owner)
    r = owner.post(
        "/bookings", json={"session_id": session_id, "seat_ids": [seat["id"]]}
    )
    if r.status_code == 201:
      booking_id = r.json()["id"]
    assert r.status_code == 201
    assert r.json()["status"] == "HELD"

    # Чужий користувач намагається скасувати → 404, як для неіснуючої броні
    r = stranger.post(f"/bookings/{booking_id}/cancel")
    assert r.status_code == 404
    error = r.json()["error"]
    assert error["code"] == "booking_not_found"
    assert error["trace_id"] == r.headers["X-Trace-Id"]

    # Бронь власника не зачеплена: статус і склад ті самі
    r = owner.get(f"/bookings/{booking_id}")
    assert r.status_code == 200
    booking = r.json()
    assert booking["status"] == "HELD"
    assert [i["seat_id"] for i in booking["items"]] == [seat["id"]]

    # Місце не звільнилось (бронь могла лишитись HELD, а місце — ні)
    assert seat_state(owner, session_id, seat["id"]) == "held"
  finally:
    if booking_id:
      cancel_booking(owner, booking_id)
    owner.close()
    stranger.close()
