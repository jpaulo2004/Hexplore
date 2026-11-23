/* A stand-in pythonw for testing the launcher under Wine (launcher/wine-test/run.sh):
 * it answers the version check, notes its command line, folder and PYTHONIOENCODING
 * in %STANDIN_LOG%, and with STANDIN_MODE=fail stops with an error, with old fails
 * the version check. */
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int wmain(int argc, wchar_t **argv)
{
    wchar_t buf[2048];
    const char *mode = getenv("STANDIN_MODE");   /* ok, fail, old */
    if (argc > 1 && wcscmp(argv[1], L"-c") == 0)
        return (mode && strcmp(mode, "old") == 0) ? 9 : 0;   /* the version check */
    FILE *f = _wfopen(_wgetenv(L"STANDIN_LOG"), L"a");
    if (f) {
        GetCurrentDirectoryW(2048, buf);
        fwprintf(f, L"cmd=%ls\ncwd=%ls\nenc=%hs\n", GetCommandLineW(), buf,
                 getenv("PYTHONIOENCODING") ? getenv("PYTHONIOENCODING") : "-");
        fclose(f);
    }
    if (mode && strcmp(mode, "fail") == 0) {
        fprintf(stderr, "Traceback (most recent call last):\n  File \"main.py\", line 1\nRuntimeError: boom from the stand-in\n");
        return 1;
    }
    return 0;
}
