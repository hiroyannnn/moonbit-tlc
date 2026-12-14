///|
/// Explicit finite domains. An enabled event has exactly one successor.
/// The JSON representations of states and names of events must be unique.
pub(all) struct Model[S, E] {
  states : Array[S]
  events : Array[E]
  init : () -> S
  step : (S, E) -> S?
  invariant : (S) -> Bool
  invariant_name : String
}

///|
fn[T : Eq] check_domain(values : Array[T], name : String) -> Unit raise Failure {
  if values.is_empty() {
    raise Failure("empty \{name} domain")
  }
  for i, value in values {
    if values.search(value) != Some(i) {
      raise Failure("duplicate \{name} at index \{i}")
    }
  }
}

///|
fn[S : Eq] state_id(
  states : Array[S],
  state : S,
  source : String,
) -> Int raise Failure {
  guard states.search(state) is Some(i) else {
    raise Failure("\{source} returned a state outside the declared domain")
  }
  i
}

///|
fn[E : ToJson] event_name(event : E) -> String raise Failure {
  guard ToJson::to_json(event) is String(name) else {
    raise Failure(
      "events must serialize to strings, e.g. enum cases without payloads",
    )
  }
  name
}

///|
/// Evaluate the entire Cartesian product, including unreachable or unsafe states.
fn[S : Eq + ToJson, E] table(
  model : Model[S, E],
  names : Array[String],
) -> Json raise Failure {
  let initial = state_id(model.states, (model.init)(), "init")
  let states = model.states.map(ToJson::to_json)
  check_domain(states, "serialized state")
  let holds = model.states.map(model.invariant)
  let next = model.states.map(s => {
    model.events.mapi((i, e) => {
      match (model.step)(s, e) {
        None => Json::null()
        Some(t) => state_id(model.states, t, names[i]).to_json()
      }
    })
  })
  {
    "states": states.to_json(),
    "events": names.to_json(),
    "init": initial.to_json(),
    "invariant": model.invariant_name.to_json(),
    "holds": holds.to_json(),
    "next": next.to_json(),
  }
}

///|
/// Replay by executing the original functions, without consulting the table.
fn[S : Eq + ToJson, E] replay(
  model : Model[S, E],
  names : Array[String],
  actions : ArrayView[String],
) -> Json raise Failure {
  let mut state = (model.init)()
  let trace : Array[Json] = []
  fn record(event : String?) -> Unit raise Failure {
    let id = state_id(model.states, state, event.unwrap_or("init"))
    trace.push({
      "id": id.to_json(),
      "event": match event {
        None => Json::null()
        Some(name) => name.to_json()
      },
      "state": ToJson::to_json(state),
      "holds": (model.invariant)(state).to_json(),
    })
  }
  record(None)
  for action in actions {
    guard names.search(action) is Some(i) else {
      raise Failure("unknown event: \{action}")
    }
    guard (model.step)(state, model.events[i]) is Some(t) else {
      raise Failure("\{action} disabled at step \{trace.length()}")
    }
    state = t
    record(Some(action))
  }
  { "invariant": model.invariant_name.to_json(), "trace": trace.to_json() }
}

///|
fn[S : Eq + ToJson, E : Eq + ToJson] dispatch(
  model : Model[S, E],
  args : Array[String],
) -> Json raise Failure {
  check_domain(model.states, "state")
  check_domain(model.events, "event")
  let names = model.events.map(event_name)
  check_domain(names, "event name")
  match args {
    [_, "table"] => table(model, names)
    [_, "replay", .. actions] => replay(model, names, actions)
    _ => raise Failure("expected table or replay [EVENT ...]")
  }
}

///|
/// Call once in a main package. The driver reads one JSON value from stdout.
pub fn[S : Eq + ToJson, E : Eq + ToJson] run(model : Model[S, E]) -> Unit {
  let result = dispatch(model, @env.args()) catch {
    Failure(msg) => Json::object({ "error": msg.to_json() })
  }
  println(result.stringify())
}
