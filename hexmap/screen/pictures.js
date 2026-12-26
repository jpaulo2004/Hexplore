// The map's pictures (12.04): photos, image layers and icon pictures, loaded by their
// content name from the engine (pic/<name>, cached by the browser for good) and decoded
// by the browser, so they show with or without Pillow.

export class Pictures {
  constructor(onLoad) {
    this.onLoad = onLoad;     // called (once per frame at most) when pictures arrive
    this.listeners = new Set();
    if (onLoad) this.listeners.add(onLoad);
    this.items = new Map();   // name -> {img, ready, failed}
    this.pending = false;
    this.key = null;
  }

  setKey(key) {
    const next = key || null;
    if (this.key === next) return;
    this.key = next;
    // Clear failed loads (e.g. attempted before auth key arrived).
    for (const [k, it] of this.items.entries()) {
      if (it.failed) this.items.delete(k);
    }
  }

  listen(fn) {
    this.listeners.add(fn);
    return () => this.listeners.delete(fn);
  }

  get(name) {
    let it = this.items.get(name);
    if (!it) {
      const img = new Image();
      it = { img, ready: false, failed: false };
      this.items.set(name, it);
      img.decoding = "async";
      img.onload = () => {
        it.ready = true;
        this.loaded();
      };
      img.onerror = () => {
        it.failed = true;
      };
      img.src = this.key
        ? `pic/${encodeURIComponent(name)}?k=${encodeURIComponent(this.key)}`
        : `pic/${encodeURIComponent(name)}`;
    }
    return it.ready ? it.img : null;
  }

  loaded() {
    if (this.pending) return;
    this.pending = true;
    requestAnimationFrame(() => {
      this.pending = false;
      for (const fn of [...this.listeners]) fn();
    });
  }

  // Whether every picture asked for has come (or failed): for the tests' settle.
  idle() {
    for (const it of this.items.values()) if (!it.ready && !it.failed) return false;
    return true;
  }
}
