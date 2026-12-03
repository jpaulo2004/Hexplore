// The app window (12.02): its title (the map's name and its unsaved mark, as the old
// screen sets it), its size kept for next time, goodbye when it closes, and a message
// box when the engine stops while the window is open.

const SIZE_WAIT_MS = 500;
const GIVE_UP_MS = 6000;   // reconnecting this long without an answer: the engine stopped

export class AppWindow {
  constructor(link, ui) {
    this.link = link;
    this.ui = ui;           // dialogs (ui.messageBox)
    this.sizeTimer = null;
    this.lostSince = null;
    this.stoppedShown = false;
  }

  start() {
    const link = this.link;
    link.on("snapshot", (m) => this.mapInfo(m.map));
    link.on("change", (m) => { if (m.map) this.mapInfo(m.map); });
    link.on("open", () => { this.lostSince = null; });
    link.on("lost", () => {
      if (this.lostSince === null) this.lostSince = performance.now();
      if (performance.now() - this.lostSince > GIVE_UP_MS) this.stopped();
    });
    link.on("stopping", () => this.stopped());
    window.addEventListener("resize", () => this.resized());
    // The page is going away: its window is closing (the engine asks about unsaved
    // changes then, in the system's own window, as this one is gone).
    window.addEventListener("pagehide", () => link.send({ t: "bye" }));
  }

  mapInfo(info) {
    if (info && info.title) document.title = info.title;
  }

  maximized() {
    return window.outerWidth >= screen.availWidth - 2 && window.outerHeight >= screen.availHeight - 2;
  }

  resized() {
    clearTimeout(this.sizeTimer);
    this.sizeTimer = setTimeout(() => {
      const zoomed = this.maximized();
      const args = { zoomed };
      if (!zoomed) args.size = [window.outerWidth, window.outerHeight];
      this.link.request("window", args).catch(() => {});
    }, SIZE_WAIT_MS);
  }

  stopped() {
    if (this.stoppedShown) return;
    this.stoppedShown = true;
    this.link.stopped = true;
    this.ui.messageBox("Hexplore has stopped", "Start Hexplore again to go on with your map.",
      [{ label: "Close", main: true, run: () => window.close() }]);
  }
}
