# Structure: how scenes are built and how they talk

Read this first in `review` when the code touches scenes, signals or who owns what. Mistakes here cost the most, because
structure is hard to change later.

## Contents

1. Small scenes
2. Signals up, calls down
3. One writer for each piece of state
4. How a node finds what it needs
5. Signals
6. Tables with one row per kind

## 1. Small scenes

- Build behaviour from small child scenes. Keep inheritance at three levels or fewer.
- **A scene you cannot name in two words does too much.**
- A reusable scene runs and can be tested alone. If it works only inside the whole game, take it apart further.
- Fewer than about five states without data of their own: an enum and `match`. Movement, fighting and animation each get their
  own state machine, side by side. More on state machines: `systems-and-export.md` section 2.

## 2. Signals up, calls down

- **Up:** a child says what happened (`died`, `item_picked_up`). It does not know who listens.
- **Down:** a parent calls its children.
- **Sideways:** two nodes that are not parent and child do not reach for each other. They talk through the node that owns them
  both.

**An event bus** is an autoload that only declares signals. It is a fair tool for news that many unrelated nodes want: the
day ended, the game is paused. It is the wrong tool between a parent and its child, and for a question that needs an answer.
It holds no state and no logic, its parameters have types, and no code depends on which listener runs first.

Watch for a handler that sends the same signal again, and for chains of handlers that only pass a signal on.

## 3. One writer for each piece of state

Every piece of state has exactly one owner that writes it. Another system that wants a change asks the system that owns it.
Two writers look like a physics fault: the state machine sets a velocity, the movement script sets it too, and the order in
the tree decides who wins.

- **Keep state that is saved apart from state that is not**, in different owners.
- **One question, one function.** When two places decide "can this person work" with their own condition, they will
  disagree. Search for the others before you change one. A second caller that does not pass a new parameter runs the old
  behaviour without a word.
- **"This branch is never reached" is proven by removing it** and running everything, not by reading.
- **Check a limit where the value is taken, not where the task is planned.** Two workers can plan with the same last unit.
  Test it with two takers in one tick.

## 4. How a node finds what it needs

| Way | Use it when |
|---|---|
| Autoload | the service is needed everywhere and lives as long as the game |
| Exported reference, or set by the parent | the editor or the parent owns the other node |
| Service lookup | the implementation must be exchangeable while the game runs |

Find references in one start-up step, not at first use. When two systems need each other at the start, let one send a signal.

## 5. Signals

- Give every signal parameter a type. More than three simple values become one typed object.
- Check before you connect. A scene that loads twice connects twice, and the handler runs twice.
- A rule in a parent's `resized` handler must not read a size that the child it shows or hides changes. It can flip for ever.
- A call or connection by name breaks without an error when someone renames the target. Give it a test. That includes every
  signal between GDScript and C#. Inside C# use the generated signal names. A payload must be a type the engine knows.

## 6. Tables with one row per kind

A new kind of building needs a row in several tables: the rules, the labels, the pictures, the save. A missing row crashes only
when the game reads it.

- **Each table gets a test over the whole enum**: every kind has a row, or the test names the exception.
- **A default is fine when it means something**, and a test shows that no shipped kind uses it.
- **One headless run places one of every kind and runs each view once.** It compares no pixels.
- **A test names a kind, never counts from the end.** `KW.WEIR == size() - 11` breaks at each new kind, in a file nobody
  touched. After adding one, search the tests for `size() - N` and `size() == N`.
- **An enum read as an order of priority is a rule.** Say so where it is declared, and test that the last one is reached.

**"The player cannot see this" names what prevents it** (a limit, a switch), with a test at the limit and one a step beyond.
