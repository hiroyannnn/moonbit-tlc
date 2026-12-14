///|
fn tiny() -> Model[Int, String] {
  {
    states: [0, 1],
    events: ["Move"],
    init: () => 0,
    step: (s, _) => if s == 0 { Some(1) } else { None },
    invariant: s => s == 0,
    invariant_name: "zero",
  }
}

///|
test "unsafe successors are retained and disabled moves are null" {
  let result = dispatch(tiny(), ["model", "table"])
  let expected : Json = {
    "states": [0, 1],
    "events": ["Move"],
    "init": 0,
    "invariant": "zero",
    "holds": [true, false],
    "next": [[1], [null]],
  }
  assert_true(result == expected)
}

///|
test "table visits every cell once, replay executes only the requested moves" {
  let mut steps = 0
  let mut checks = 0
  let model = {
    ..tiny(),
    events: ["First", "Second"],
    step: (s, _) => {
      steps += 1
      Some(1 - s)
    },
    invariant: s => {
      checks += 1
      s == 0
    },
  }
  ignore(dispatch(model, ["model", "table"]))
  assert_true(steps == 4 && checks == 2)
  ignore(dispatch(model, ["model", "replay", "Second"]))
  assert_true(steps == 5 && checks == 4)
}

///|
fn rejected(model : Model[Int, String], args : Array[String]) -> Bool {
  ignore(dispatch(model, args)) catch {
    Failure(_) => return true
  }
  false
}

///|
test "reject incomplete and ambiguous domains" {
  let table = ["model", "table"]
  assert_true(rejected({ ..tiny(), states: [], }, table))
  assert_true(rejected({ ..tiny(), events: [], }, table))
  assert_true(rejected({ ..tiny(), states: [0, 0, 1], }, table))
  assert_true(rejected({ ..tiny(), events: ["Move", "Move"], }, table))
  assert_true(rejected({ ..tiny(), init: () => 2, }, table))
  assert_true(rejected({ ..tiny(), step: (_, _) => Some(2), }, table))
}

///|
test "replay rejects unknown and disabled events" {
  assert_true(rejected(tiny(), ["model", "replay", "Unknown"]))
  assert_true(rejected(tiny(), ["model", "replay", "Move", "Move"]))
}
