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

/* Large-body fallback: an unlinked O_RDWR temp file (anonymous-file
   semantics -- no fname kept, no teardown unlink possible or needed).
   The directory comes from the shell's TMPDIR resolver (bash parity: an
   unusable $TMPDIR falls back to /tmp); O_EXCL creation prevents symlink
   clobber and races. */
static int	hdoc_file_backing(t_shell *state, t_string *body)
{
	char	*path;
	int		fd;

	path = tmp_mkstemp_heap(tmp_dir(state), "polish_hdoc_XXXXXX", &fd);
	if (!path)
		critical_error_errno_ctx((char *)tmp_dir(state));
	unlink(path);
	xfree(path);
	ft_assert(write_to_file((char *)body->ctx, fd) == 0);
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
   file.  The pointer into state->redirects is taken HERE, after body
   expansion, because expansion can push new entries and realloc the
   vector. */
void	hdoc_attach_backing(t_shell *state, int idx, t_string *body)
{
	t_redir	*r;
	int		p[2];

	r = &((t_redir *)state->redirects.ctx)[idx];
	if (body->len <= HDOC_PIPE_MAX)
	{
		if (pal_pipe(p))
			critical_error_errno_ctx("pipe");
		if (body->len)
			ft_assert(write_to_file((char *)body->ctx, p[1]) == 0);
		close(p[1]);
		r->fd = p[0];
		return ;
	}
	r->fd = hdoc_file_backing(state, body);
}
