# Placing people and props in a reverse view

The director chooses this aid during normal film planning. Use it when a wrong distance would change what the audience believes. Could the fencer reach the fountain in one step? Is the pot still at the sofa end of the table? For an ordinary conversation, clear landmarks and eyelines usually suffice. Keep the existing review and any guided approvals.

## Decide from the accepted shot

1. Keep the [normal room workflow](FILM_RULES.md#two-views-per-room-must-stages-1-to-3). For a planned return, include the opening in the initial room comparison as usual. Flag any dependence on a prior action in the room map. Keep continuous movement in its chain. A new angle inside a clip does not need a new start picture.
2. Before a **separate, unstarted scene**, find the last accepted clear view of this particular action. Check what moved since then, including during close-ups or other storylines. If the planned picture still works, keep it. If the source take changes, revisit the dependent picture. Use a frame as evidence of state, never another opening as the new background.
3. For a meaningful discrepancy, look for the four corners of **one fixed physical rectangle** in both the accepted view and the empty target view. Use a rug or paving for feet, the tabletop for a pot. Use separate calculations for separate surfaces. Skip the calculation if the shape changed, corners are uncertain, the feet are in the air or the contact is hidden. Describe the zone relative to landmarks instead. A hand, gaze, sword tip or seat height needs its own visual check.

## Optional calculation

Save measured pixel coordinates in a small UTF-8 JSON file in the project. Each pair is horizontal distance from the left and vertical distance down from the top of its own picture. Use the same crop and scale for a view and all its measurements. List the source corners in order around the perimeter. At each index in `target`, give **the very same physical corner**. In this example the first corner moves from far left to near right after a half turn. Check the correspondence against landmarks, since a wrong cyclic shift can look mathematically valid.

```json
{
  "source": [[190,315],[755,315],[914,475],[41,475]],
  "target": [[899,482],[51,482],[223,322],[730,322]],
  "target_size": [960,540],
  "objects": [
    {"name":"fencer","points":[[385,404],[502,412]]},
    {"name":"opponent","points":[[126,408],[232,401]]}
  ]
}
```

From the repository root, with the path to your own file, run

```sh
python tools/wb_ground.py projects/watch/ground.json
```

Use one point for the center of the object's base or two ground contacts for a stance. The tool averages the two contacts on the floor before projecting them into the new view. This example gives roughly (52.2%, 66.1%) and (74.1%, 66.6%) of the full target frame. These are estimates. The tool cannot tell whether two pictures show the same place.

## Use the hint once

On `ok: true`, add just the returned `prompt` line to the **still image** request. Keep the ordinary description of sides, depth, posture, identities and props. Use the empty target view and the usual character and prop references. When the chosen image route allows it, also supply the accepted film frame as evidence of state, as in the placement trials. Tell the image model to keep the target camera and background. Respect reference limits and permissions. This extra frame stays out of the H3 reference list. On `ok: false`, missing input or an uncertain match, use normal staging without coordinates. No new model, dependency or project field is required.

Compare the new picture with the accepted positions, scale, landmarks and body direction. Check the space needed for the next action. Use a new filename for a correction and update only the pending scene's `image` in `production.json`. Keep the usual image review and project checks. Record the source take, frame and decision in the existing correction log. Keep the approved plan, H3 reference order and video prompts free of coordinate data. Never overwrite an input bound to a take. Follow the normal retry path for work already rendered.

In stage 1 check the first clear view, the movement and the ending in context. A correct start cannot guarantee that an object stays visible or that a blow lands. Judge what the viewer can see. Keep a credible take with a small discrepancy.
