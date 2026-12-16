// What each command does in the new screen (12.04 on). A command not built yet does
// nothing (its key stays its own until its stage); `has` says which are.

export class Commands {
  constructor() {
    this.table = new Map();
    this.currentTool = () => null;
    // fn(id) -> true when the mode holds the command back (14.09); it says why itself.
    this.gate = null;
  }

  add(id, fn) {
    this.table.set(id, fn);
  }

  has(id) {
    return this.table.has(id);
  }

  tool() {
    return this.currentTool();
  }

  run(id) {
    const fn = this.table.get(id);
    if (!fn) return false;
    if (this.gate && this.gate(id)) return true;
    fn();
    return true;
  }
}
