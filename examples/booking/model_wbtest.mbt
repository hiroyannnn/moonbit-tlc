///|
test "either person can book first, only the holder can cancel" {
  let empty = initial()
  let a : State = { a: true, b: false, }
  let b : State = { a: false, b: true, }
  assert_true(step(empty, BookA) == Some(a))
  assert_true(step(empty, BookB) == Some(b))
  assert_true(step(empty, CancelA) == None)
  assert_true(step(empty, CancelB) == None)
  assert_true(step(a, BookB) == None)
  assert_true(step(b, BookA) == None)
  assert_true(step(a, CancelB) == None)
  assert_true(step(b, CancelA) == None)
  assert_true(step(a, CancelA) == Some(empty))
  assert_true(step(b, CancelB) == Some(empty))
}

///|
test "fault changes only BookB from the A-only state, and preserves A" {
  let domain = model(step)
  let a : State = { a: true, b: false, }
  let both : State = { a: true, b: true, }
  let mut changes = 0
  for s in domain.states {
    for e in domain.events {
      if step(s, e) != broken_step(s, e) {
        changes += 1
        assert_true(s == a && e == BookB)
        assert_true(broken_step(s, e) == Some(both))
      }
    }
  }
  assert_true(changes == 1)
  assert_false(no_double_booking(both))
}
