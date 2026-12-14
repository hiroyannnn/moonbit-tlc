///|
enum Event {
  Increment
  Reset
} derive(Eq, ToJson)

///|
fn initial() -> Int {
  0
}

///|
fn step(value : Int, event : Event) -> Int? {
  match event {
    Increment if value < 2 => Some(value + 1)
    Reset => Some(0)
    _ => None
  }
}

///|
fn bounded(value : Int) -> Bool {
  0 <= value && value <= 2
}

///|
fn main {
  @tlc.run({
    states: [0, 1, 2],
    events: [Increment, Reset],
    init: initial,
    step,
    invariant: bounded,
    invariant_name: "bounded",
  })
}
