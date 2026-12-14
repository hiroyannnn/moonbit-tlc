///|
pub fn model(transition : (State, Event) -> State?) -> @tlc.Model[State, Event] {
  {
    states: [
      { a: false, b: false, },
      { a: true, b: false, },
      { a: false, b: true, },
      { a: true, b: true, },
    ],
    events: [BookA, BookB, CancelA, CancelB],
    init: initial,
    step: transition,
    invariant: no_double_booking,
    invariant_name: "no_double_booking",
  }
}
