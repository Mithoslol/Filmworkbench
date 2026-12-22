# Filmworkbench 0.4.7 · A world that adds up, and music written in code

**Places and changes that must add up.** While planning, the agent now asks which shots depend on another shot: the same square seen from the other side, a fire that has gone out. For each one it picks the simplest means, such as a running chain, two views of a room or a short area plan. If nothing depends, nothing is added, so a free montage stays free. When an accepted clip has changed something, the clip decides how it looks from then on. [The rule](FILM_RULES.md#places-and-changes-that-must-add-up-must-stages-1-to-3)

**Music written in code.** An autonomous film is still finished with its original sound. The agent then composes a quiet score for the finished cut and calculates it on the CPU, as a second file. It can place a note on the exact frame of a turn, and it leaves room for speech and silence. No music model, no samples, no GPU time. Say so if you don't want it. [How it works](MUSIC.md)

`tools/wb_score.py` is new and needs NumPy, SciPy and imageio-ffmpeg. Existing projects keep their plans, pictures and render settings.

[What we tested, and what is open](VALIDATION.md)
