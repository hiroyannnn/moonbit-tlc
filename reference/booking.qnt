module booking {
  var a: bool
  var b: bool

  action init = all { a' = false, b' = false }

  action bookA = all {
    not(a) and not(b),
    a' = true, b' = b,
  }
  action bookB = all {
    not(a) and not(b),
    a' = a, b' = true,
  }
  action cancelA = all { a, a' = false, b' = b }
  action cancelB = all { b, a' = a, b' = false }

  action step = any { bookA, bookB, cancelA, cancelB }

  val noDoubleBooking = not(a and b)
}
