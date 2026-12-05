/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   collect3.c                                         :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: dlesieur <dlesieur@student.42.fr>          +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/06/10 04:00:00 by dlesieur          #+#    #+#             */
/*   Updated: 2026/06/10 04:00:00 by dlesieur         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "heredoc_private.h"
#include "sys.h"
#include "helpers.h"
#include <unistd.h>
#include <fcntl.h>
#include <stdlib.h>
#include <errno.h>
#include <string.h>

/* Large-body fallback: an unlinked O_RDWR temp file (anonymous-file
   semantics -- no fname kept, no teardown unlink possible or needed).
   The directory comes from the shell's TMPDIR resolver (bash parity: an
   unusable $TMPDIR falls back to /tmp, which tmp_mkstemp also does when
   dir + name does not fit); O_EXCL creation prevents symlink clobber and
   races. Failure is reported and returned as -1 so the command fails the
   way a failed `<file` does; it must not take the whole shell down (bash
   runs it). A failed write (ENOSPC) takes the same exit: the fd is
   closed and errno saved before close can clobber it. The slot's fd
   stays -1, so nothing is left to consume, and `*err` carries the errno
   for the message, which is NOT printed here: this runs at gather time,
   before the command's redirects to the left of the heredoc (a
   `2>/dev/null`) are applied. heredoc_redir reports it in order. */
static int	hdoc_file_backing(t_shell *state, t_string *body, int *err)
{
	char	*path;
	int		fd;

	path = tmp_mkstemp_heap(tmp_dir(state), "polish_hdoc_XXXXXX", &fd);
	if (!path)
		return (*err = errno, -1);
	unlink(path);
	xfree(path);
	if (write_to_file((char *)body->ctx, fd) != 0)
	{
		*err = errno;
		close(fd);
		return (-1);
	}
	lseek(fd, 0, SEEK_SET);
	return (fd);
}

/* Give the redirect at `idx` its backing fd, now that the expanded body
   size is known.  Small bodies (<= HDOC_PIPE_MAX) get a PIPE, like bash
   >= 5.1: write the body into the write end, close it, hand the read end
   to the redirect -- zero filesystem traffic, which matters when a loop
   body re-materializes its heredoc every iteration.  A fresh pipe's
   kernel buffer always holds PIPE_BUF bytes without a reader, so the
   write cannot block.  Bigger bodies fall back to the unlinked temp
   file.  Either way the fd is parked at >= 10 like a file redirect's:
   a command with `4<<A 5<<B` resolves both before applying either, and a
   read end that sat on 4 was overwritten by the first dup2 (the pipe is
   the lowest free fd, so which target it hit depended on what leaked
   before).  The pointer into state->redirects is taken HERE, after body
   expansion, because expansion can push new entries and realloc the
   vector. */
void	hdoc_attach_backing(t_shell *state, int idx, t_string *body)
{
	t_redir	*r;
	int		p[2];

	r = &((t_redir *)state->redirects.ctx)[idx];
	r->here_err = 0;
	if (body->len <= HDOC_PIPE_MAX)
	{
		if (pal_pipe(p))
			critical_error_errno_ctx("pipe");
		if (body->len)
			ft_assert(write_to_file((char *)body->ctx, p[1]) == 0);
		close(p[1]);
		r->fd = p[0];
	}
	else
		r->fd = hdoc_file_backing(state, body, &r->here_err);
	if (r->fd >= 0 && !redir_park_fd(r))
		r->here_err = errno;
}
