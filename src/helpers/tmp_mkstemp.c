/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   tmp_mkstemp.c                                      :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: dlesieur <dlesieur@student.42.fr>          +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/04 00:00:00 by dlesieur          #+#    #+#             */
/*   Updated: 2026/12/04 00:00:00 by dlesieur         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "libft.h"
#include "sys.h"
#include "helpers.h"
#include <errno.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

/* One attempt: `name` (a template ending in XXXXXX) in `dir`, O_EXCL,
   mode 0600. The descriptor stays inheritable, as before: #412 (a
   redirect on fd >= 3 is never undone in-process) must not become
   visible to children through this change. Its path is left in buf.
   ENAMETOOLONG when it does not fit in cap -- checked before
   buf[len - 1] is read, since ft_strlcpy returns strlen(dir), which a
   long dir puts past the buffer. */
static int	mkstemp_in(const char *dir, char *buf, size_t cap,
		const char *name)
{
	size_t	len;

	len = ft_strlcpy(buf, dir, cap);
	if (len >= cap)
		return (errno = ENAMETOOLONG, -1);
	if (len && buf[len - 1] != '/')
		len = ft_strlcat(buf, "/", cap);
	if (len >= cap || ft_strlcat(buf, name, cap) >= cap)
		return (errno = ENAMETOOLONG, -1);
	return (mkstemp(buf));
}

/* Create a scratch file in `dir` (already vetted by tmp_dir /
   tmp_dir_valid). bash falls back to /tmp when the chosen directory
   cannot hold the file (a 1010-char $TMPDIR vetted fine, yet
   dir + "/name" exceeds PATH_MAX), so a path-shaped failure retries once
   in TMP_DIR; buf must hold TMP_DIR + name too. Returns the open fd, or
   -1 with the errno of the last attempt.
   Caveat: ENOSPC / EMFILE are not retried -- another directory would not
   help. */
int	tmp_mkstemp(const char *dir, char *buf, size_t cap, const char *name)
{
	int	fd;

	fd = mkstemp_in(dir, buf, cap, name);
	if (fd >= 0 || ft_strcmp(dir, TMP_DIR) == 0)
		return (fd);
	if (errno != ENAMETOOLONG && errno != ENOENT && errno != EACCES
		&& errno != ENOTDIR)
		return (fd);
	return (mkstemp_in(TMP_DIR, buf, cap, name));
}

/* tmp_mkstemp with the path on the heap, sized to fit: callers sit on
   recursive frames ($(..) inside $(..)) where a PATH_MAX array per level
   is stack the fast path should not spend. The caller xfree()s the path
   after unlinking it. Returns NULL (fd = -1) on failure, with the errno
   of the failed attempt kept across the xfree, which may clobber it. */
char	*tmp_mkstemp_heap(const char *dir, const char *name, int *fd)
{
	size_t	cap;
	char	*path;
	int		err;

	cap = ft_strlen(dir) + ft_strlen(TMP_DIR) + ft_strlen(name) + 2;
	path = xmalloc(cap);
	if (!path)
		return (*fd = -1, NULL);
	*fd = tmp_mkstemp(dir, path, cap, name);
	if (*fd < 0)
	{
		err = errno;
		xfree(path);
		return (errno = err, NULL);
	}
	return (path);
}

/* bash's text for a heredoc / herestring scratch file that could not be
   created or filled, identical for both: no directory field, `err` is
   the saved errno.  Written to `fd`: the command's stderr as the
   redirects left of the failing one leave it. */
void	tmp_here_error(t_shell *state, int fd, int err)
{
	ft_fdprintf(fd, "%s: cannot create temp file for here-document: %s\n",
		state->ctx, strerror(err));
}
