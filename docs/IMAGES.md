# Images before video

Build the film's images before submitting clips. The video runner accepts finished local image files; it does not call an image service. Bring your own images or configure an authorized image tool in your chat host.

1. Make a portrait and a full-body reference for each fictional character, with consistent face and clothes. Keep movable story props on separate reference sheets.
2. Make an **empty location view**: architecture, fixed furniture, light and camera position, without people. Keep this as a reusable room reference. If the film shows the room from both sides, make [a second empty view](FILM_RULES.md#two-views-per-room-must-stages-1-to-3) looking back.
3. Generate each scene's **opening frame from those references**: the location, portrait/full-body references of the visible characters, and relevant props. Specify where each character stands or sits, their facing direction, camera and the actual starting state. Plan the intended change separately in the clip directions. This is reference-conditioned image generation. Check the generated placement before video; do not assume that mentioning a character in the video prompt will place them correctly.
4. Put the reviewed opening image in `scene.image`. In quality mode, `scene.refs` lists, as single pictures: portrait and full body of each visible character, then the empty views of the room, then the current state of important props. In the prompt describe only the side of the room a shot shows. `<Picture 1>` in the prompt means the first entry of `refs`; `image` isn't counted. In Fast, put the character reference images or a reviewed identity sheet for each character in `scene.refs`. These feed identity references at strength 0.7. Empty `refs: []` still works. Fast voice-reference conditioning is unavailable; sound is native to the clip.

```json
{"image":"images/kitchen_opening.png","refs":["images/anna_portrait.png","images/anna_body.png","images/ben_portrait.png","images/ben_body.png","images/kitchen_a_empty.png","images/kitchen_b_empty.png"],
 "shots":[{"prompt":"Your scene directions","frames":243,"seed":1234}]}
```

For Fast, use character identity references here, not an empty-room or prop sheet: Fast RefMods treat each entry as an identity. Keep room/prop conditioning in the composed opening frame. Quality retains its separate reference-conditioning route.

## Keep a room the same

In the v0.3.0 test film most faults came from the start pictures. Three rules prevent them ([examples](STAGES.md#three-rules-for-pictures)):

1. **Room anchor.** Always start from the empty room picture of the same viewing direction plus the characters' portrait and full-body pictures, and from the floor map in `plan.md`. Never use one start picture to make another. H3 gets the empty views too: [two views per room](FILM_RULES.md#two-views-per-room-must-stages-1-to-3).
2. **One comparison per room** before its first clip: all its start pictures side by side. Same walls, doors and furniture, same heights, matching eyelines.
3. **Prop sheet.** One picture per state of an important object, listed in the prop table, and added to `refs` of the scenes that show that state.

In quality mode add each reference as its own picture. Don't combine several views in one image there.

## Preferred subscription image route

Use the image tool supplied by your ChatGPT/Codex host and eligible subscription, or your own compatible subscription adapter. No image tool or provider skill is included in this repository. An API purchase is not part of this default. Subscription quotas and permissions still apply. Do not silently substitute a paid image API.

No image tool in your agent, as in a plain Claude Code setup? Use `--image-route provided`: the agent writes one prompt per picture and names the file, you make the pictures in ChatGPT or another service and save them in the project.

This is the preferred route for spatial edits and reverse views in the tested workflow. Keep one image family throughout a film. Generate 16:9 images. The tested adapter accepts at most five reference images per call: a room plus portraits and full bodies for two characters already fills that budget. If you need more, combine several of them into one sheet for the image tool (never for the film's `refs`), or make the picture in two edits. Check the actual limit of your host tool; it may differ.

## Local alternative

Use **Krea 2 from text** for character originals and empty locations, then **H3-Image from references** for composition and scene openings. You must configure your own local still-image runner or ComfyUI workflows. The video CLI does not ship a still-image renderer. `setup --image-route local` inventories the tested model names/core nodes; `--image-ready` records that you have configured the runner, not that image quality was automatically verified.

| Component | Tested starting settings |
|---|---|
| Krea 2 Turbo text images | 8 steps, CFG 1, Euler/simple; full body 896×1344, portrait 1024×1280, empty room 1728×960 |
| H3-Image composition/edit | 4 MP, 6 steps, CFG 1, Euler/simple, no negative prompt; label reference roles as `<Picture n>` |
| H3-Image from text | Same settings; a white reference at the target size was preferred in two motifs × two seeds. This is a limited observation. |

Use [Krea 2 model sources](https://huggingface.co/Comfy-Org/Krea-2) and [H3-Image model sources](https://huggingface.co/Comfy-Org/MiniMax-H3-Image), under their own terms. Put diffusion models in `ComfyUI/models/diffusion_models`, encoders in `models/text_encoders`, VAEs in `models/vae`. `setup` prints exact tested names and destinations. Nothing is installed or downloaded automatically. Local use does not mean every model has unrestricted commercial terms. The full local image-to-film route is less thoroughly validated than the preferred route.

### A reverse view needs its own spatial check

The tested local method used **Qwen-Image-2.1-Edit**, not H3-Image alone: mirror the **empty** main room view, repaint the far wall/end of the viewing axis with Qwen-Edit, then composite only that region through a mask. Use the resulting opposite-room view as an additional spatial reference when composing the reverse shot. Do not mirror a populated shot blindly: body sides reverse too. Asymmetric rooms need a floor plan/blockout and a separate check of doors, windows, props and screen direction.

This method worked well in one café comparison (the G4 reverse-view test); it is not a guarantee for arbitrary rooms. Check the exact Qwen checkpoint's terms before use; it is an optional additional dependency, not required for the free Fast video path. H3-Image alone has not established a reliable opposite view in these tests.

Identity references improved one paired pi-H3 film according to its reviewer. This does not establish an artifact-free model or an automatic detector for transparent hands, duplicate figures, wrong rooms, lip sync or pronunciation. Review motion and listen to the finished soundtrack.
