"""The offer to install Pillow (14b), as the old screen's (app.require_pillow and
install_pillow, dialogs.PillowInstallDialog). A request that needs Pillow answers with the
question (`needed`); the screen asks it (screen/pillow.js), starts the install and follows
it in its window, then sends the request again.

A page can only start, follow or cancel the install: the command is deps.INSTALL_COMMAND,
and nothing a page sends goes into it. pip runs in deps.InstallJob's own thread, so the
engine keeps answering meanwhile. There is one install at a time, whoever asks for it; it
stops with the engine, so closing Hexplore never waits for it.
"""

from . import deps

LINE_LENGTH = 70   # pip's last line is cut to this, as today


def needed(engine):
    """The answer of a request that needs Pillow when it isn't there: the question, and
    whether an install is running already (its window shows instead of asking)."""
    job = _job(engine)
    return {"pillow": {"title": "Pillow needed",
                       "text": "This feature needs Pillow. Install it now?",
                       "running": job is not None and not job.done}}


def _job(engine):
    return getattr(engine, "pillow_job", None)


def _state(job):
    """How the install is going: {"line": pip's last line, "done"}, and once it is done
    "cancelled", "ok" (Pillow can be used now) or "failed" ({title, text})."""
    if job is None:
        return {"line": "", "done": True, "cancelled": True}
    line = job.last_line() or "Starting..."
    if len(line) > LINE_LENGTH:
        line = line[:LINE_LENGTH - 3] + "..."
    out = {"line": line, "done": job.done}
    if not job.done:
        return out
    if job.cancelled:
        return dict(out, cancelled=True)
    if job.succeeded:
        deps.refresh_import_paths()
        if deps.pillow_available():
            return dict(out, ok=True)
        summary = "pip finished, but Pillow still can't be imported."
    else:
        summary = job.summary()
    return dict(out, failed={
        "title": "Pillow install failed",
        "text": f"{summary}\n\nYou can install it yourself from a terminal with:\n\n"
                f"    {deps.manual_command()}\n\nThen restart the app."})


def op_start(engine, screen, args):
    """Start the install, unless one is running (then this follows it) or Pillow came
    meanwhile."""
    job = _job(engine)
    if job is None or job.done:
        if deps.pillow_available():
            return {"line": "", "done": True, "ok": True}
        job = engine.pillow_job = deps.InstallJob(deps.INSTALL_COMMAND)
        engine.on_stop.append(job.cancel)
        job.start()
    return _state(job)


def op_follow(engine, screen, args):
    return _state(_job(engine))


def op_cancel(engine, screen, args):
    job = _job(engine)
    if job is not None and not job.done:
        job.cancel()


OPS = {
    "pillow.start": op_start,
    "pillow.follow": op_follow,
    "pillow.cancel": op_cancel,
}
