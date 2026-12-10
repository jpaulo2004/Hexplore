// Find (Stage 14b, built by Gemini; 14.01 made this file and its hook-ups). Empty until
// Gemini builds it: nothing of Find shows while BUILT is false.
//
// What it builds, as today: the left panel's Find section and the Find bar that floats
// over the map in Annotate and Showcase (legacy_ui/find_panel.py, overlay_column.FindBar),
// with the engine's search behind them (Document.search; requests in hexmap/door_find.py).
//
// The hook-ups (main.js; docs/planning/stage-14-gemini.md has them in full):
//   start(ctx) is called once, as the screen starts, with
//     ctx.link, ctx.ask(op, args)   the engine: ask() also shows an answer's note
//     ctx.map                       the map (MapView)
//     ctx.setFind({hexes, dim, outline})   what the map shows of Find (map.setFind)
//     ctx.goToHex([q, r])           select a hex and center the map on it (go_to_hex)
//     ctx.coordMode()               the coordinate style in use ("Axial", "Cube", "Offset")
//     ctx.frozen()                  whether Space freezes hover effects (map.frozen)
//     ctx.settings(), ctx.setSetting(key, value), ctx.theme(), ctx.mapInfo(), ctx.note(text)
//     ctx.section                   the Find section (fill ctx.section.body)
//     ctx.bar                       the Find bar's floating panel (fill ctx.bar.body)
//     ctx.onChange(fn)              fn(message, kind) for each "snapshot" and "change"
//     ctx.tips, ctx.frame           tooltips (ctx.tips.add(el, text)) and the frame
//   and returns {focus()}: Ctrl+F and Edit > Find... call focus().

export const BUILT = false;   // set true once Find is built: then it all shows

export function start(_ctx) {
  return null;
}
