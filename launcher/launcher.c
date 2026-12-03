/* Click here to start.exe: starts Hexplore on Windows without a console window.
 *
 * It looks for a Python that runs without a console (pythonw), best first:
 *   1. pythonw.exe on PATH
 *   2. the py launcher's pyw.exe, asked for Python 3 (-3)
 *   3. the Python install manager's %LOCALAPPDATA%\Python\bin\pythonw.exe
 *   4. the Pythons registered under Software\Python\PythonCore (newest first),
 *      by their WindowedExecutablePath (or pythonw.exe in their InstallPath)
 * and skips any that is older than 3.9 or has no tkinter (a quick check run
 * before using it). It then starts main.py, from this program's own folder,
 * passing along whatever this program was given (so a .hexmap file dropped on it
 * opens). Python's output goes to %TEMP%\Hexplore.log, made new on every launch.
 *
 * It watches the first 30 seconds: if the app stops with an error in that time,
 * it shows Python's message. If no Python will do, it says how to get one.
 *
 * Built on Linux with Zig (see build.md); Unicode throughout (wWinMain).
 *
 * The same source builds "Click here to start (new screen).exe" when NEW_SCREEN is
 * defined at build time: it starts main.py --new-screen (before whatever it was given)
 * and logs to %TEMP%\Hexplore (new screen).log. Nothing else differs.
 */
#define WIN32_LEAN_AND_MEAN
#ifndef UNICODE          /* -municode defines it already */
#define UNICODE
#endif
#ifndef _UNICODE
#define _UNICODE
#endif
#include <windows.h>
#include <stdlib.h>
#include <wchar.h>

#define TITLE L"Hexplore"
#ifdef NEW_SCREEN
#define LOG_NAME L"Hexplore (new screen).log"
#define EXE_NAME L"Click here to start (new screen).exe"
#define SCREEN_ARG L"--new-screen "
#define RUN_ARG L" --new-screen"
#else
#define LOG_NAME L"Hexplore.log"
#define EXE_NAME L"Click here to start.exe"
#define SCREEN_ARG L""
#define RUN_ARG L""
#endif
#define WATCH_MS 30000          /* how long the app is watched for an early error */
#define CHECK_MS 20000          /* how long a Python may take to answer the check */
#define MAX_CANDIDATES 48
#define BIG 4096                /* characters in a path or a command line */
#define SHOWN_TAIL 1800         /* characters of Python's message shown in the box */

/* A Python to try: the program and what goes before main.py ("-3" for pyw). */
typedef struct {
    wchar_t exe[MAX_PATH * 2];
    const wchar_t *pre;
} Candidate;

static Candidate candidates[MAX_CANDIDATES];
static int n_candidates = 0;

static int file_exists(const wchar_t *path)
{
    DWORD a = GetFileAttributesW(path);
    return a != INVALID_FILE_ATTRIBUTES && !(a & FILE_ATTRIBUTE_DIRECTORY);
}

static void add_candidate(const wchar_t *exe, const wchar_t *pre)
{
    int i;
    if (n_candidates >= MAX_CANDIDATES || !exe[0] || !file_exists(exe))
        return;
    for (i = 0; i < n_candidates; i++)   /* the same Python found twice */
        if (_wcsicmp(candidates[i].exe, exe) == 0)
            return;
    wcsncpy(candidates[n_candidates].exe, exe, MAX_PATH * 2 - 1);
    candidates[n_candidates].exe[MAX_PATH * 2 - 1] = 0;
    candidates[n_candidates].pre = pre;
    n_candidates++;
}

static void add_from_path(const wchar_t *name, const wchar_t *pre)
{
    wchar_t found[MAX_PATH * 2];
    if (SearchPathW(NULL, name, NULL, MAX_PATH * 2, found, NULL))
        add_candidate(found, pre);
}

/* ------------------------------------------------------------------ registry */
typedef struct {
    int major, minor;
    wchar_t exe[MAX_PATH * 2];
} Registered;

static int newer_first(const void *a, const void *b)
{
    const Registered *x = a, *y = b;
    if (x->major != y->major)
        return y->major - x->major;
    return y->minor - x->minor;
}

static int read_string(HKEY key, const wchar_t *name, wchar_t *out, DWORD chars)
{
    DWORD type = 0, bytes = (chars - 1) * sizeof(wchar_t);
    if (RegQueryValueExW(key, name, NULL, &type, (BYTE *)out, &bytes) != ERROR_SUCCESS ||
        (type != REG_SZ && type != REG_EXPAND_SZ))
        return 0;
    out[bytes / sizeof(wchar_t)] = 0;
    return out[0] != 0;
}

/* The Pythons registered in one hive and view, newest first (PEP 514). */
static void add_registered(HKEY hive, REGSAM view)
{
    HKEY core, tag_key;
    Registered found[32];
    int n = 0, i;
    DWORD index = 0;
    wchar_t tag[128], path[MAX_PATH * 2];
    if (RegOpenKeyExW(hive, L"Software\\Python\\PythonCore", 0, KEY_READ | view, &core)
        != ERROR_SUCCESS)
        return;
    for (;;) {
        DWORD len = 128;
        if (RegEnumKeyExW(core, index++, tag, &len, NULL, NULL, NULL, NULL) != ERROR_SUCCESS)
            break;
        if (n >= 32)
            break;
        wchar_t sub[200];
        _snwprintf(sub, 200, L"%ls\\InstallPath", tag);
        sub[199] = 0;
        if (RegOpenKeyExW(core, sub, 0, KEY_READ | view, &tag_key) != ERROR_SUCCESS)
            continue;
        path[0] = 0;
        if (!read_string(tag_key, L"WindowedExecutablePath", path, MAX_PATH * 2)) {
            /* Older installs only give the folder: pythonw.exe is in it. */
            if (read_string(tag_key, NULL, path, MAX_PATH * 2 - 16)) {
                size_t k = wcslen(path);
                if (k && path[k - 1] != L'\\')
                    wcscat(path, L"\\");
                wcscat(path, L"pythonw.exe");
            }
        }
        RegCloseKey(tag_key);
        if (!path[0])
            continue;
        found[n].major = _wtoi(tag);
        found[n].minor = wcschr(tag, L'.') ? _wtoi(wcschr(tag, L'.') + 1) : 0;
        wcsncpy(found[n].exe, path, MAX_PATH * 2 - 1);
        found[n].exe[MAX_PATH * 2 - 1] = 0;
        n++;
    }
    RegCloseKey(core);
    qsort(found, n, sizeof(Registered), newer_first);
    for (i = 0; i < n; i++)
        add_candidate(found[i].exe, L"");
}

static void find_candidates(void)
{
    wchar_t local[MAX_PATH * 2];
    add_from_path(L"pythonw.exe", L"");
    add_from_path(L"pyw.exe", L"-3");
    if (GetEnvironmentVariableW(L"LOCALAPPDATA", local, MAX_PATH)) {
        wcscat(local, L"\\Python\\bin\\pythonw.exe");
        add_candidate(local, L"");
    }
    add_registered(HKEY_CURRENT_USER, 0);
    add_registered(HKEY_LOCAL_MACHINE, KEY_WOW64_64KEY);
    add_registered(HKEY_LOCAL_MACHINE, KEY_WOW64_32KEY);
}

/* ------------------------------------------------------------------ running */
static HANDLE open_log(const wchar_t *path)
{
    SECURITY_ATTRIBUTES sa = {sizeof(sa), NULL, TRUE};   /* the child inherits it */
    return CreateFileW(path, GENERIC_WRITE, FILE_SHARE_READ | FILE_SHARE_WRITE, &sa,
                       CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
}

/* Start a program with no console window; its output goes to `out`. */
static HANDLE start(const wchar_t *exe, wchar_t *cmdline, const wchar_t *dir, HANDLE out)
{
    STARTUPINFOW si;
    PROCESS_INFORMATION pi;
    SECURITY_ATTRIBUTES sa = {sizeof(sa), NULL, TRUE};
    HANDLE nul = CreateFileW(L"NUL", GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE, &sa,
                             OPEN_EXISTING, 0, NULL);
    BOOL ok;
    ZeroMemory(&si, sizeof(si));
    si.cb = sizeof(si);
    si.dwFlags = STARTF_USESTDHANDLES;
    si.hStdInput = nul;
    si.hStdOutput = out;
    si.hStdError = out;
    ok = CreateProcessW(exe, cmdline, NULL, NULL, TRUE, CREATE_NO_WINDOW, NULL, dir, &si, &pi);
    if (nul != INVALID_HANDLE_VALUE)
        CloseHandle(nul);
    if (!ok)
        return NULL;
    CloseHandle(pi.hThread);
    return pi.hProcess;
}

/* Is this Python 3.9 or newer, with tkinter? */
static int python_will_do(const Candidate *c, const wchar_t *dir)
{
    wchar_t cmd[BIG];
    DWORD code = 1;
    HANDLE p;
    _snwprintf(cmd, BIG, L"\"%ls\" %ls -c \"import sys, tkinter; "
               L"sys.exit(0 if sys.version_info >= (3, 9) else 9)\"", c->exe, c->pre);
    cmd[BIG - 1] = 0;
    p = start(c->exe, cmd, dir, NULL);
    if (!p)
        return 0;
    if (WaitForSingleObject(p, CHECK_MS) != WAIT_OBJECT_0) {
        TerminateProcess(p, 1);
        CloseHandle(p);
        return 0;
    }
    GetExitCodeProcess(p, &code);
    CloseHandle(p);
    return code == 0;
}

/* What this program was given, after its own name, as it was typed. */
static const wchar_t *passed_arguments(void)
{
    const wchar_t *s = GetCommandLineW();
    if (*s == L'"') {
        s++;
        while (*s && *s != L'"')
            s++;
        if (*s)
            s++;
    } else {
        while (*s && *s != L' ' && *s != L'\t')
            s++;
    }
    while (*s == L' ' || *s == L'\t')
        s++;
    return s;
}

/* The end of the log, as text, for the message box. */
static void read_log_tail(const wchar_t *path, wchar_t *out, int chars)
{
    HANDLE f = CreateFileW(path, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE, NULL,
                           OPEN_EXISTING, 0, NULL);
    static char bytes[SHOWN_TAIL * 3 + 1];
    DWORD got = 0;
    LARGE_INTEGER size;
    int n;
    out[0] = 0;
    if (f == INVALID_HANDLE_VALUE)
        return;
    if (GetFileSizeEx(f, &size) && size.QuadPart > (LONGLONG)(sizeof(bytes) - 1)) {
        LARGE_INTEGER at;
        at.QuadPart = size.QuadPart - (LONGLONG)(sizeof(bytes) - 1);
        SetFilePointerEx(f, at, NULL, FILE_BEGIN);
    }
    ReadFile(f, bytes, sizeof(bytes) - 1, &got, NULL);
    CloseHandle(f);
    bytes[got] = 0;
    n = MultiByteToWideChar(CP_UTF8, 0, bytes, (int)got, out, chars - 1);
    out[n > 0 ? n : 0] = 0;
    /* Keep the last SHOWN_TAIL characters, from the start of a line. */
    n = (int)wcslen(out);
    if (n > SHOWN_TAIL) {
        wchar_t *cut = out + n - SHOWN_TAIL, *nl = wcschr(cut, L'\n');
        if (nl)
            cut = nl + 1;
        memmove(out, cut, (wcslen(cut) + 1) * sizeof(wchar_t));
    }
}

static int message(const wchar_t *text, UINT icon)
{
    return MessageBoxW(NULL, text, TITLE, MB_OK | icon | MB_SETFOREGROUND);
}

int WINAPI wWinMain(HINSTANCE inst, HINSTANCE prev, PWSTR args, int show)
{
    wchar_t dir[MAX_PATH * 2], main_py[MAX_PATH * 2], log[MAX_PATH * 2], text[BIG];
    static wchar_t cmd[BIG * 2], tail[SHOWN_TAIL * 3 + 1];
    wchar_t *slash;
    HANDLE out, p;
    DWORD code = 0;
    int i;
    (void)inst; (void)prev; (void)args; (void)show;

    /* This program's folder: main.py must be next to it. */
    GetModuleFileNameW(NULL, dir, MAX_PATH * 2);
    slash = wcsrchr(dir, L'\\');
    if (slash)
        *slash = 0;
    _snwprintf(main_py, MAX_PATH * 2, L"%ls\\main.py", dir);
    main_py[MAX_PATH * 2 - 1] = 0;
    if (!file_exists(main_py)) {
        message(L"main.py isn't next to this program.\n\nKeep \"" EXE_NAME L"\" "
                L"in the Hexplore folder, next to main.py, and start it from there.",
                MB_ICONERROR);
        return 1;
    }
    /* Python writes its messages as UTF-8, so the box can show them. */
    SetEnvironmentVariableW(L"PYTHONIOENCODING", L"utf-8");

    find_candidates();
    for (i = 0; i < n_candidates; i++) {
        if (!python_will_do(&candidates[i], dir))
            continue;
        GetTempPathW(MAX_PATH, log);
        wcscat(log, LOG_NAME);
        out = open_log(log);
        _snwprintf(cmd, BIG * 2, L"\"%ls\" %ls \"%ls\" %ls%ls", candidates[i].exe,
                   candidates[i].pre, main_py, SCREEN_ARG, passed_arguments());
        cmd[BIG * 2 - 1] = 0;
        p = start(candidates[i].exe, cmd, dir, out == INVALID_HANDLE_VALUE ? NULL : out);
        if (out != INVALID_HANDLE_VALUE)
            CloseHandle(out);
        if (!p)
            continue;
        /* Watch the start: still running after 30 seconds means it started well. */
        if (WaitForSingleObject(p, WATCH_MS) == WAIT_OBJECT_0) {
            GetExitCodeProcess(p, &code);
            if (code != 0) {
                read_log_tail(log, tail, SHOWN_TAIL * 3 + 1);
                _snwprintf(text, BIG, L"Hexplore stopped while starting.\n\nPython said:\n\n"
                           L"%ls\n\nThe whole message is in %ls", tail[0] ? tail :
                           L"(nothing)", log);
                text[BIG - 1] = 0;
                message(text, MB_ICONERROR);
            }
        }
        CloseHandle(p);
        return (int)code;
    }
    message(L"Hexplore needs Python 3.9 or newer, with tkinter, and none was found on this "
            L"computer.\n\nInstall Python from python.org (tick \"Add python.exe to PATH\"), "
            L"then double-click this program again.\n\nOr open a terminal in this folder and "
            L"run:  py main.py" RUN_ARG, MB_ICONWARNING);
    return 1;
}
