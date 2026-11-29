/*
 * no_trace_marker.so - keep Mesa's gpuvis CPU tracing switched off on the Steam Frame.
 *
 * The SteamOS Mesa (26.3.0-devel) is built with util_gpuvis CPU trace markers. At startup it opens tracefs
 * trace_marker; from then on every GL draw formats begin/end marker strings and write()s them there. The writes
 * fail (EBADF) for an ordinary user, but the formatting and the syscalls still run. A 1990s-style GL1 renderer
 * issuing thousands of small draws per frame loses most of its CPU budget to it (Quake II VR: ~6500 failed writes
 * per frame). Failing the open makes util_gpuvis disable itself.
 *
 * Use: LD_PRELOAD=/home/steamos/PCVR/bin/no_trace_marker.so in a game's launch wrapper.
 * Build: cc -O2 -shared -fPIC -o no_trace_marker.so no_trace_marker.c -ldl
 */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <stdarg.h>
#include <string.h>
#include <sys/types.h>

static int is_marker(const char *p)
{
    size_t n = p ? strlen(p) : 0;
    return n >= 12 && strcmp(p + n - 12, "trace_marker") == 0;
}

#define WRAP(name)                                                                    \
    int name(const char *path, int flags, ...)                                        \
    {                                                                                 \
        static int (*real)(const char *, int, ...);                                   \
        mode_t mode = 0;                                                              \
        if (flags & (O_CREAT | O_TMPFILE)) {                                          \
            va_list ap;                                                               \
            va_start(ap, flags);                                                      \
            mode = va_arg(ap, mode_t);                                                \
            va_end(ap);                                                               \
        }                                                                             \
        if (is_marker(path)) {                                                        \
            errno = EACCES;                                                           \
            return -1;                                                                \
        }                                                                             \
        if (!real)                                                                    \
            real = (int (*)(const char *, int, ...))dlsym(RTLD_NEXT, #name);          \
        return real(path, flags, mode);                                               \
    }

WRAP(open)
WRAP(open64)
