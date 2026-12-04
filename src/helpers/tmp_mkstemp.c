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
#include <unistd.h>

/* The one place that decides where the shell's scratch files live.
   $TMPDIR when set and non-empty, TMP_DIR otherwise -- the same rule the
   heredoc backing file already followed. Five other sites hard-coded
   "/tmp", so a user (or a hardened service) pointing TMPDIR at a private
   directory still had fc, herestrings, $(..) captures and =(..) files
   landing in the world-writable one (Sonar c:S5443).
     `name` is the file-name template ending in XXXXXX; the result is
   created O_EXCL with mode 0600 by mkstemp and its path is left in buf.
   Returns the open fd, or -1 (errno set; ENAMETOOLONG when it does not
   fit in cap -- checked before buf[len - 1] is read, since ft_strlcpy
   returns strlen(dir), which a long TMPDIR puts past the buffer).
   Caveat: TMPDIR is read from the process environment, not from a shell
   variable that was assigned but never exported. */
int	tmp_mkstemp(char *buf, size_t cap, const char *name)
{
	const char	*dir;
	size_t		len;

	dir = getenv("TMPDIR");
	if (!dir || !*dir)
		dir = TMP_DIR;
	len = ft_strlcpy(buf, dir, cap);
	if (len >= cap)
		return (errno = ENAMETOOLONG, -1);
	if (len && buf[len - 1] != '/')
		len = ft_strlcat(buf, "/", cap);
	if (len >= cap || ft_strlcat(buf, name, cap) >= cap)
		return (errno = ENAMETOOLONG, -1);
	return (mkstemp(buf));
}
