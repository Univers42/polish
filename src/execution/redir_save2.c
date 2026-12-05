/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   redir_save2.c                                      :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: dlesieur <dlesieur@student.42.fr>          +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/05 12:00:00 by dlesieur          #+#    #+#             */
/*   Updated: 2026/12/05 12:00:00 by dlesieur         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "execution_private.h"
#include "sys.h"

/* Put one frame's fds back, last saved first, so a save sitting above a
   later target is released only after that target is restored.  A copy of
   -1 means the fd was closed before the command: close it again. */
static void	fdsave_undo(t_fdsave *sv)
{
	while (sv->n > 0)
	{
		sv->n--;
		if (sv->sv[sv->n] >= 0)
		{
			dup2(sv->sv[sv->n], sv->tgt[sv->n]);
			close(sv->sv[sv->n]);
		}
		else if (sv->tgt[sv->n] >= 0)
			close(sv->tgt[sv->n]);
	}
	if (sv->tgt != sv->itgt)
		xfree(sv->tgt);
	sv->tgt = sv->itgt;
}

/* Normal end of an in-process command: undo and unlink the frame.  A fork
   never gets here (the child exits). */
void	redir_save_end(t_shell *state, t_fdsave *sv)
{
	state->fd_frames = sv->prev;
	fdsave_undo(sv);
}

/* Called by exit_clean: undo every frame this process owns, innermost
   first, before the EXIT trap runs.  Frames inherited across a fork belong
   to the parent and are skipped; undoing them in the child would repoint
   its own stdout (a pipeline stage's pipe) at the parent's saved one.
   Caveat: bash leaves a function call's redirections in place on an
   explicit `exit` inside the function; this unwinds them like every other
   frame, so an EXIT trap sees them closed. */
void	redir_save_unwind(t_shell *state)
{
	t_fdsave	*sv;

	while (state->fd_frames && state->fd_frames->owner == getpid())
	{
		sv = state->fd_frames;
		state->fd_frames = sv->prev;
		fdsave_undo(sv);
	}
}
