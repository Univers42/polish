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

#define _GNU_SOURCE
#include "libft.h"
#include "sys.h"
#include "helpers.h"
#include <errno.h>
#include <fcntl.h>
#include <stdlib.h>
#include <unistd.h>

/* Create a scratch file `name` (a template ending in XXXXXX) in `dir`
   (already vetted by tmp_dir / tmp_dir_valid), O_EXCL, mode 0600, and
   O_CLOEXEC so the descriptor cannot leak into a child. Its path is left
   in buf. Returns the open fd, or -1 (errno set; ENAMETOOLONG when it
   does not fit in cap -- checked before buf[len - 1] is read, since
   ft_strlcpy returns strlen(dir), which a long dir puts past the
   buffer). */
int	tmp_mkstemp(const char *dir, char *buf, size_t cap, const char *name)
{
	size_t	len;

	len = ft_strlcpy(buf, dir, cap);
	if (len >= cap)
		return (errno = ENAMETOOLONG, -1);
	if (len && buf[len - 1] != '/')
		len = ft_strlcat(buf, "/", cap);
	if (len >= cap || ft_strlcat(buf, name, cap) >= cap)
		return (errno = ENAMETOOLONG, -1);
	return (mkostemp(buf, O_CLOEXEC));
}

/* tmp_mkstemp with the path on the heap, sized to fit: callers sit on
   recursive frames ($(..) inside $(..)) where a PATH_MAX array per level
   is stack the fast path should not spend. The caller xfree()s the path
   after unlinking it. Returns NULL (fd = -1) on failure. */
char	*tmp_mkstemp_heap(const char *dir, const char *name, int *fd)
{
	size_t	cap;
	char	*path;

	cap = ft_strlen(dir) + ft_strlen(name) + 2;
	path = xmalloc(cap);
	if (!path)
		return (*fd = -1, NULL);
	*fd = tmp_mkstemp(dir, path, cap, name);
	if (*fd < 0)
		return (xfree(path), NULL);
	return (path);
}
