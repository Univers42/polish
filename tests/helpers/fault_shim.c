/* Fault-injection shim for the tests: preloaded (LD_PRELOAD /
   DYLD_INSERT_LIBRARIES) into the shell under test to make one libc call
   fail on demand, so error paths that need a full disk or a process
   limit can be exercised deterministically.

     FAULT=mkstemp   mkstemp() fails with ENOSPC
     FAULT=write     write() of >= 60000 bytes to fd > 2 fails with ENOSPC
     FAULT=fork      fork() fails with EAGAIN

   Caveat: the write fault keys on size, so it also hits any other large
   write to a descriptor above 2; the tests only use it around a single
   large heredoc. SIP-protected binaries ignore DYLD_INSERT_LIBRARIES. */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <errno.h>
#include <stdlib.h>
#include <string.h>
#include <sys/types.h>
#include <unistd.h>

#ifdef __APPLE__
# define FN(n) my_##n
# define REAL(n) n
# define INTERPOSE(n) \
	__attribute__((used)) static struct { void *r; void *o; } \
	ip_##n __attribute__((section("__DATA,__interpose"))) \
	= { (void *)my_##n, (void *)n }
#else
# define FN(n) n
# define REAL(n) ((typeof(&n))dlsym(RTLD_NEXT, #n))
# define INTERPOSE(n)
#endif

static int	fault_is(const char *what)
{
	const char	*f;

	f = getenv("FAULT");
	return (f && strcmp(f, what) == 0);
}

int	FN(mkstemp)(char *tmpl)
{
	if (fault_is("mkstemp"))
		return (errno = ENOSPC, -1);
	return (REAL(mkstemp)(tmpl));
}

ssize_t	FN(write)(int fd, const void *buf, size_t n)
{
	if (fd > 2 && n >= 60000 && fault_is("write"))
		return (errno = ENOSPC, -1);
	return (REAL(write)(fd, buf, n));
}

pid_t	FN(fork)(void)
{
	if (fault_is("fork"))
		return (errno = EAGAIN, -1);
	return (REAL(fork)());
}

INTERPOSE(mkstemp);
INTERPOSE(write);
INTERPOSE(fork);
