// The screen's end of the engine's door (12.01): one WebSocket, said hello to with this
// screen's id and its last number. A hiccup carries on from that number; a reload keeps
// the id (the engine still has the screen's view) and gets a fresh snapshot, as the page
// lost what it had drawn. Numbered messages (snapshots and changes) must come in order;
// a gap asks to catch up.

const RETRY_MS = [100, 250, 500, 1000, 2000];

export class Link {
  constructor() {
    this.screen = sessionStorage.getItem("hexplore-screen");
    this.n = null;          // the last number taken in, in this page's life
    this.ws = null;
    this.handlers = {};     // message type -> [fn]
    this.waiting = new Map();   // request id -> {resolve, reject}
    this.nextId = 1;
    this.tries = 0;
    this.everConnected = false;
    this.stopped = false;
    this.hello = {};
  }

  on(type, fn) {
    (this.handlers[type] = this.handlers[type] || []).push(fn);
  }

  emit(type, msg) {
    for (const fn of this.handlers[type] || []) fn(msg);
  }

  url() {
    const u = new URL("ws", location.href);
    u.protocol = location.protocol === "https:" ? "wss:" : "ws:";
    return u.href;
  }

  start() {
    const ws = new WebSocket(this.url());
    this.ws = ws;
    ws.onopen = () => {
      this.tries = 0;
      this.everConnected = true;
      ws.send(JSON.stringify(Object.assign({ t: "hello", screen: this.screen, after: this.n }, this.hello)));
      this.emit("open", {});
    };
    ws.onmessage = (e) => this.receive(JSON.parse(e.data));
    ws.onclose = () => {
      if (this.ws !== ws) return;
      this.ws = null;
      for (const [, w] of this.waiting) w.reject(new Error("The connection to Hexplore was lost."));
      this.waiting.clear();
      if (this.stopped) return;
      this.emit("lost", { tries: this.tries });
      const wait = RETRY_MS[Math.min(this.tries, RETRY_MS.length - 1)];
      this.tries += 1;
      setTimeout(() => this.start(), wait);
    };
  }

  receive(msg) {
    if (msg.t === "welcome") {
      this.screen = msg.screen;
      sessionStorage.setItem("hexplore-screen", msg.screen);
      this.emit("welcome", msg);
      return;
    }
    if (msg.t === "reply") {
      const w = this.waiting.get(msg.id);
      if (w) {
        this.waiting.delete(msg.id);
        w.resolve(msg);
      }
      return;
    }
    if (msg.t === "stopping") {
      this.stopped = true;
      this.emit("stopping", msg);
      return;
    }
    if (typeof msg.n === "number") {
      if (msg.t !== "snapshot" && this.n !== null && msg.n !== this.n + 1) {
        if (msg.n > this.n + 1) this.send({ t: "catchup", after: this.n });
        return;   // a gap: wait for what was missed; an old one: already had it
      }
      this.n = msg.n;
    }
    this.emit(msg.t, msg);
  }

  send(msg) {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) this.ws.send(JSON.stringify(msg));
  }

  // A request to the engine; resolves with its reply ({ok, value, error}).
  request(op, args = {}) {
    const id = this.nextId++;
    return new Promise((resolve, reject) => {
      if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
        reject(new Error("Not connected to Hexplore."));
        return;
      }
      this.waiting.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ t: "req", id, op, args }));
    });
  }
}
