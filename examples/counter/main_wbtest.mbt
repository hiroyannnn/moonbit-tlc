///|
test "reset can stutter and increment stops at the bound" {
  assert_true(step(initial(), Reset) == Some(0))
  assert_true(step(1, Increment) == Some(2))
  assert_true(step(2, Increment) == None)
  assert_true(step(2, Reset) == Some(0))
  assert_false(bounded(3))
}
