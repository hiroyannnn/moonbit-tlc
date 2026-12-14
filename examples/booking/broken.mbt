///|
/// A single weakened guard. Preserve A's reservation so the violation is visible.
pub fn broken_step(s : State, event : Event) -> State? {
  match (event, s.a, s.b) {
    (BookA, false, false) => Some({ a: true, b: false, })
    (BookB, _, false) => Some({ a: s.a, b: true, })
    (CancelA, true, _) => Some({ a: false, b: s.b, })
    (CancelB, _, true) => Some({ a: s.a, b: false, })
    _ => None
  }
}
