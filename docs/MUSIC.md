# Film music written in code

The agent composes a score for the finished cut and calculates the sound on the CPU. No music model, no samples, no service, no GPU time. Its strength is timing: an accent can sit on the exact frame of a blow. Its weakness is realism: a calculated violin is not a violinist. Write for the strength.

## When

- **Autonomous film:** finish and deliver the film with its original sound. Then deliver the same cut once more with a score, as a second file. The master stays untouched and the user can compare. Skip the second file if the user doesn't want music.
- **Guided film or single clip:** only on request.
- **How much music** the film gets is the agent's decision. Where a storm, a voice or silence already carries a scene, the score can shrink to a single note or stay out. Long stretches without music are part of a score.

## What works

| Lean on | Be careful with |
|---|---|
| Soft string beds, low drones, single plucked or struck notes, low drums, dry clicks, glassy air | Solo melodies that pretend to be a real violin, voice or guitar; big orchestra; drum kit |
| A few events exactly on a visible turn | Accents on every cut, step or gesture; a second rhythm beside footsteps, knocking or machines |
| One small idea from the story that changes as the story does | A new theme per character |
| Room to breathe | Music that explains what we already see |

**Genre is a clue, not a recipe.** Two horror films can need opposite scores. First say in one sentence what the music adds to this film that picture and sound don't already give. If in doubt, fewer notes: code makes it easy to add one more voice, run or build-up, and that is where it starts to sound artificial. Synthetic colours are at home in science fiction and dreams. In a quiet drama they should be soft enough that nobody asks which instrument it is.

## How

1. **Finish the cut first,** with its trims, sound repairs and credit. Use `picture('FILM.mp4')[1]` from `wb_score` for the duration in seconds. Rounding the duration for display can cost hundreds of samples. The WAV must match within one sample. The decoded film sound allows one AAC block plus a millisecond for container rounding. Give each new score and mix a fresh filename. A later trim needs a new mix.
2. **Look and listen.** List the cuts, the spoken lines and the few moments where something turns. Find the frame of each turn in single pictures; word times from a transcript can be up to a second off. If the film's own sound has clear tones, choose a key that agrees. Where the film already plays music, stay out. Take cuts, words and tones from the very file you will mix.
3. **Write the arc before the notes.** For each stretch: what the audience should feel, how present the music is, where it breathes. Follow the turns this film really has. A threat often works best when it arrives quietly, a blow after a short gap, a joke with a rest behind it. **If the film's own sound already marks the moment, leave it alone:** pause before it, or answer after it.
4. **Compose in a script** with `tools/wb_score.py`. It has the instruments, and its opening lines show an example. Put single notes into the pauses between lines. Time the endings as carefully as the entries: when the light goes out, the last note must have faded too. `level` shapes only the held beds; bells, plucks and drums ring on by themselves. `rest(start, end)` silences everything, echo included.
5. **Mix** into a separate file:
   ```sh
   python tools/wb_score.py mix FILM.mp4 projects/watch/music/score.wav --out FILM_music.mp4 --report film-transcript.json --script projects/watch/music/score.py
   ```
   The film's sound and picture stay as they are, and a receipt records what went in. You need NumPy, SciPy and imageio-ffmpeg. Leave `finish.score` empty: it would put the music into the master itself.
6. **Check.** Aim for about 20 dB between a line and the music, and at least 18. The tool lists closer lines. The distance is approximate, because it measures the whole film sound during the line, so judge a whisper or a noisy line by a transcript of the mix. The tool also checks picture, timing and true peak, and refuses a file with a fault. Many films are already close to full level. There it lowers the score for a moment, never the film, and reports by how much. Compare the important accents and pauses with their frames. Then look for the places where the music is much louder than the film, or runs for a long time without a rest. Take out notes there first. A fresh reviewer helps: in our tests most first versions had too many. If you can't listen, say so when you hand it over.

`Score.save(..., film=..., report=...)` lowers a passage that covers a voice in slow ramps. It is a safety net. If it lowers more than 3 or 4 dB, write that passage quieter instead, or the audience will hear the music duck.
