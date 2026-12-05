/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   redirect_here_error.c                              :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: dlesieur <dlesieur@student.42.fr>          +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/05 00:00:00 by dlesieur          #+#    #+#             */
/*   Updated: 2026/12/05 00:00:00 by dlesieur         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "expander_private.h"
#include "tmp_dir.h"
#include <unistd.h>

/* Which fd the redirects in done[0, n) leave `fd` pointing at: the last one
   that targets it wins, a `>&N` is followed through the ones before it, a
   `>&-` leaves it closed (-1), none leaves `fd` itself.  Redirects
   are resolved first and applied later, so this replays the order bash
   applies them in.  Iterative: a `>&N` chain can be as long as the command
   line, and recursing once per link overflowed the stack. */
static int	fd_after(t_shell *state, t_vec_int *done, size_t n, int fd)
{
	const t_redir	*r;
	int				idx;

	while (n > 0)
	{
		idx = *(int *)vec_idx(done, --n);
		r = vec_idx(&state->redirects, (size_t)idx);
		if (r->src_fd != fd && !(r->both && fd == STDERR_FILENO))
			continue ;
		if (r->close_fd)
			return (-1);
		if (!r->is_dup)
			return (r->fd);
		fd = r->fd;
	}
	return (fd);
}

/* Print the pending here-document / here-string scratch-file failure
   (state->here_err) where bash does: on the stderr the redirects to the
   LEFT of the failing one have made, so `cat 2>/dev/null <<< big` is silent
   and `cat <<< big 2>/dev/null` is not.  `done` holds the redirects
   resolved before the failing one.  Silent when that stderr is closed.
   Returns 1 when there was a failure to report.
   The scratch file is created while the list is resolved, before any of it
   is applied, which is why the message cannot simply be printed there. */
int	report_here_failure(t_shell *state, t_vec_int *done)
{
	int	fd;

	if (!state->here_err)
		return (0);
	fd = fd_after(state, done, done->len, STDERR_FILENO);
	if (fd >= 0)
		tmp_here_error(state, fd, state->here_err);
	state->here_err = 0;
	return (1);
}
