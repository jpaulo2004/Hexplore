// Image layers' handles and crop mode, with File > Import Image... (Stage 14b, built by
// Gemini; 14.01 made this file and its hook-ups). Empty until Gemini builds it: nothing
// of it shows while BUILT is false.
//
// What it builds, as today: the picked image's frame, handles and crop mode on the map
// (legacy_ui/image_handles.py, image_tiles.preview and crop_preview), the picked image's
// controls under the Layers section's list (layers_panel.py's place box: X, Y, Width,
// Height, Rotation, Lock, Crop, Reset crop and their description), and File > Import
// Image... (app.import_image, require_pillow); requests in hexmap/door_images.py.
//
// The hook-ups (main.js; docs/planning/stage-14-gemini.md has them in full):
//   start(ctx) is called once, as the screen starts, with
//     ctx.link, ctx.ask(op, args)   the engine: ask() also shows an answer's note
//     ctx.map                       the map (MapView); its handles canvas, over the tiles
//                                   and under the marks: push a drawer fn(ctx2d) on
//                                   ctx.map.handles, call ctx.map.marksChanged() to redraw
//     ctx.images                    the image layers as drawn (images.js's ImageLayer)
//     ctx.picked()                  the image picked in the Layers list, or null
//     ctx.box                       the box under the Layers section's list, to fill
//     ctx.mode()                    the mode: "paint", "annotate" or "showcase" (handles
//                                   show in Paint only, S6-4)
//     ctx.settings(), ctx.setSetting(key, value), ctx.theme(), ctx.mapInfo(), ctx.note(text)
//     ctx.onChange(fn)              fn(message, kind) for each "snapshot" and "change"
//     ctx.tips, ctx.frame           tooltips (ctx.tips.add(el, text)) and the frame
//   and returns {importImage(), pick(id or null), press(e, x, y), modeChanged(mode)}:
//   File > Import Image... and Add image... call importImage(); the Layers rows call
//   pick() (main.js's pickImage); a left press on the map is offered to press() first
//   (true: it was a handle's, the tool doesn't get it); modeChanged() on a mode change.

export const BUILT = false;   // set true once it is built: then it all shows

export function start(_ctx) {
  return null;
}
