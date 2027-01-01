// Counts the instructions that a program takes from its opening of /mark/from to its opening of /mark/to, neither of which is there. Loaded
// before the C library, on Linux x86-64. The processor stops after each instruction while its trap flag is set; the program itself is told,
// by a signal, and counts. So no other program looks into it and no right is needed. The number goes to the file that STEPS names, and
// after it how often each place in the program was passed.
#define _GNU_SOURCE
#include <fcntl.h>
#include <signal.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <ucontext.h>
#include <unistd.h>

enum { TRAP = 0x100 };
static volatile int on, stop;
static unsigned long count, low, high;
static unsigned *passed;

static void step(int s, siginfo_t *i, void *context) {
    (void)s, (void)i;
    greg_t *r = ((ucontext_t *)context)->uc_mcontext.gregs;
    if (stop) {
        r[REG_EFL] &= ~(greg_t)TRAP;
        return;
    }
    if (on) {
        unsigned long at = (unsigned long)r[REG_RIP];
        count++;
        if (at >= low && at < high) passed[at - low]++;
    }
    on = 1;
    r[REG_EFL] |= TRAP;
}

static void begin(void) {
    char line[4400], self[4097] = {0};
    unsigned long from, to;
    if (readlink("/proc/self/exe", self, 4096) < 1) abort();
    FILE *maps = fopen("/proc/self/maps", "r");
    if (!maps) abort();
    low = ~0ul;
    while (fgets(line, sizeof line, maps))
        if (strstr(line, self) && sscanf(line, "%lx-%lx", &from, &to) == 2) {
            if (from < low) low = from;
            if (to > high) high = to;
        }
    fclose(maps);
    if (high <= low || !(passed = calloc(high - low, sizeof *passed))) abort();
    struct sigaction a = {0};
    a.sa_sigaction = step;
    a.sa_flags = SA_SIGINFO;
    if (sigaction(SIGTRAP, &a, 0)) abort();
    raise(SIGTRAP);
}

static void end(void) {
    stop = 1;
    // The flag is down once this call is over.
    getppid();
    FILE *out = fopen(getenv("STEPS"), "w");
    if (!out) abort();
    fprintf(out, "all %lu\n", count);
    for (unsigned long i = 0; i < high - low; i++)
        if (passed[i]) fprintf(out, "%lx %u\n", i, passed[i]);
    fclose(out);
}

static int opened(int dir, const char *path, int flags, int mode) {
    // The C library opens files for the two below by names of its own, not by these.
    if (!strcmp(path, "/mark/from")) begin();
    if (!strcmp(path, "/mark/to")) end();
    return (int)syscall(SYS_openat, dir, path, flags, mode);
}

#define MODE int mode = 0; if (flags & (O_CREAT | O_TMPFILE)) { va_list v; va_start(v, flags); mode = va_arg(v, int); va_end(v); }
int open(const char *path, int flags, ...) { MODE return opened(AT_FDCWD, path, flags, mode); }
int open64(const char *path, int flags, ...) { MODE return opened(AT_FDCWD, path, flags, mode); }
int openat(int dir, const char *path, int flags, ...) { MODE return opened(dir, path, flags, mode); }
int openat64(int dir, const char *path, int flags, ...) { MODE return opened(dir, path, flags, mode); }
