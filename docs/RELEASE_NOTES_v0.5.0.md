# Filmworkbench 0.5.0 · Fast, with the same characters and voices

**A second way through the same workshop.** [Fast](FAST.md) uses the plan, pictures, voices, rules and checks of Quality. Only the render recipe differs: 1344×768 instead of 960×544, four steps instead of eight, and a shorter overlap between clips. All clips of a scene are turned into video together, and you review the scene as a whole. The finished film is enlarged to 1080p on the CPU.

Ask for it: "make it in Fast", or `init --mode fast`. **Quality stays the default.** A Fast film can't be refined in stage 2 or 3.

**The old fast mode has a new name.** What used to be `--mode fast` is now `--mode pi-h3`. Films you started with it go on as before, and a preference you saved for it stays with it. [How it works](PI_H3.md)

**Film rules, for both ways.** The maintainer watched a nine-minute Fast film closely. Most of the weak points came from planning, not rendering. New in [Film rules](FILM_RULES.md): fit the clip to the action as well as the talk, cut to the decisive movement when danger calls, leave listeners free instead of telling them to stand still, show a machine together with what it moves, show the whole jump, keep one fixed thing beside each face, and keep talk out of `summary`. [Direction](DIRECTION.md) has a new note on setting the mood with one colour and one lamp.

**Fights in Fast.** Two test scenes held up across cuts and a join, and the optional WAS adapter now works in Fast too. [Direction](DIRECTION.md#cutting-for-action) shows where our test fights stalled when every blow was written out, and what to write instead.

**Voice samples in one command.** `workbench.py voice` cuts a sample and notes which clip it came from. Correcting one scene then no longer has to set aside others because of an unknown sample.

**Safer corrections, for both ways.** Voice samples with a complete source history are now traced back to discarded takes, even through several copies. Putting the film together again in the middle of a repair keeps the finished scenes. If ComfyUI was restarted and lost a job, the runner says so at once.

**Less waiting.** Before each render the runner used to ask ComfyUI for a list of every node it has. It now asks only about the ones it uses. On our machine, with many add-ons installed, that took 15 to 20 seconds. Now it takes a fraction of a second.

Quality films you have started keep their settings and accepted clips. For the same project, the graphs sent to ComfyUI are identical to those of 0.4.9.

[What we tested](VALIDATION.md)
