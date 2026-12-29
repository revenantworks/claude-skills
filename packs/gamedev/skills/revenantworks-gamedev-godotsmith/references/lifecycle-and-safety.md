# Nodes that go away, and threads

Read this second in `review`. Most faults here show up only when a scene closes, reloads or is under load.

## Contents

1. Freeing nodes
2. After an `await`
3. Signals that stay connected
4. Overriding engine functions
5. Threads
6. Nodes and state in tests

## 1. Freeing nodes

- Use `queue_free()`, not `free()`, while the game runs. The engine may still be working with the node.
- Never change a list of children while you walk through it. It skips nodes without a word. Walk through a copy.
- Between `queue_free()` and the end of the frame other code can still reach the node. Whoever keeps a reference checks
  `is_instance_valid()` before using it.

## 2. After an `await`

**Look here first in code written by an AI.** After any `await` (a timer, a signal, an animation) the node
may be gone. The code goes on in an object that no longer exists, and it crashes far from the cause. Check that the node is
still valid after every `await` that can last a frame, and return if not.

In a test, wait for the engine to process an input before you check its effect.

## 3. Signals that stay connected

A connection to a method ends when its node is freed. **A lambda that does not use `self` belongs to no node and stays
connected.** It then runs with whatever it captured. Disconnect it when the node leaves the tree, or connect it for one call
only. In C#, remove a `+=` connection or a capturing lambda yourself in `_ExitTree`.

Test it: load the scene twice and check that the number of connections did not grow.

## 4. Overriding engine functions

- **Call `super()` first when the parent is another script with the same function** (`_ready`, `_process`, `_input`). Godot
  does not do it for you. When the parent is an engine class there is nothing to call, and `super()` does not parse.
- **Do not give a helper a name the parent class uses.** Both start with an underscore. A helper called `_run_scene` in an
  `EditorPlugin` is read as a wrong override, and the editor switches the plugin off without a message. Use a prefix such as
  `_on_` or `_cmd_`.

## 5. Threads

1. **Never touch a node in the scene tree from another thread**, not even to read. Copy the data before the thread starts, and
   hand the result back with a deferred call.
2. Never read or write a resource from two threads, and never `await` a signal in a thread.
3. Never wait for a pool task inside another pool task. Both wait for ever.

Small jobs are slower in a thread. Do not start a thread in every frame. Keep a few running.

## 6. Nodes and state in tests

- Free every node through the test framework (`autofree`). Otherwise it leaks into the next test.
- **Tests that pass alone and fail together share state.** Look at autoloads and `static` values first, and reset them before
  each test. Running it again is how a real fault stays hidden.
- **A generated world kept in a cache is shared too.** Work on a copy, or undo exactly what the test changed.
- **A failing test must fail for the expected reason.** "Function does not exist" is not the same as "wrong result".
- Do not test the engine, private details or exact pixels. A headless run draws nothing.
