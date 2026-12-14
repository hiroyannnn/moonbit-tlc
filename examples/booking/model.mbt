///|
pub(all) struct State {
  a : Bool
  b : Bool
} derive(Eq, ToJson)

///|
pub(all) enum Event {
  BookA
  BookB
  CancelA
  CancelB
} derive(Eq, ToJson)

///|
pub fn initial() -> State {
  { a: false, b: false, }
}

///|
pub fn step(s : State, event : Event) -> State? {
  match (event, s.a, s.b) {
    (BookA, false, false) => Some({ a: true, b: false, })
    (BookB, false, false) => Some({ a: false, b: true, })
    (CancelA, true, _) => Some({ a: false, b: s.b, })
    (CancelB, _, true) => Some({ a: s.a, b: false, })
    _ => None
  }
}

///|
pub fn no_double_booking(s : State) -> Bool {
  !(s.a && s.b)
}
