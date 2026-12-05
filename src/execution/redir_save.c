/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   redir_save.c                                       :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: dlesieur <dlesieur@student.42.fr>          +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/05 12:00:00 by dlesieur          #+#    #+#             */
/*   Updated: 2026/12/05 12:00:00 by dlesieur         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "execution_private.h"
#include "sys.h"

/* Save and restore of every fd a command's redirections will touch, for a
   command that runs in the shell process (builtin, function, compound).
   Issue #412: only 0-2 used to come back, so `: 4</etc/hosts` left fd 4
   open for the rest of the script and for every child.  One helper serves
   all in-process callers so they cannot drift apart.

   Caveat: a target that was open with FD_CLOEXEC comes back without it
   (dup2 clears the flag).  Only user-addressable fds are ever targets, so
   a shell-owned close-on-exec fd is only affected if the script redirects
   onto its number. */

/* True iff `fd` is a scratch fd the resolver opened for this command.
   Every redirection is resolved before any is applied, and the resolver
   parks its fds at >= 10, so `: 10>b` with fd 10 free finds the NEW file
   sitting on its own target: the fd is open, but was not open before. */
static int	is_resolver_scratch(t_shell *state, t_executable_node *exe,
						int fd)
{
	size_t	i;
	t_redir	*r;

	i = 0;
	while (i < exe->redirs.len && exe->redirs.ctx)
	{
		r = &((t_redir *)state->redirects.ctx)[
			*(int *)vec_idx(&exe->redirs, i++)];
		if (r->fd == fd && !r->is_dup && !r->close_fd)
			return (1);
	}
	return (0);
}

/* Largest target of this command, floored at 10 like save_fd: a save made
   at or below a later target would be overwritten by that redirection. */
static int	save_floor(t_shell *state, t_executable_node *exe)
{
	size_t	i;
	int		top;
	int		fd;

	top = 9;
	i = 0;
	while (i < exe->redirs.len && exe->redirs.ctx)
	{
		fd = ((t_redir *)state->redirects.ctx)[
			*(int *)vec_idx(&exe->redirs, i++)].src_fd;
		if (fd > top)
			top = fd;
	}
	return (top + 1);
}

/* Record `fd` once.  The copy is taken above `floor`, or is -1 when the fd
   was closed (or is the resolver's own scratch), so restore closes it. */
static void	fdsave_add(t_fdsave *sv, int fd, int floor, int scratch)
{
	size_t	i;
	int		copy;

	i = 0;
	while (i < sv->n)
		if (sv->tgt[i++] == fd)
			return ;
	copy = -1;
	if (!scratch && fd >= 0)
		copy = fcntl(fd, F_DUPFD_CLOEXEC, floor);
	if (!scratch && fd >= 0 && copy < 0 && fcntl(fd, F_GETFD) >= 0)
		copy = dup(fd);
	sv->tgt[sv->n] = fd;
	sv->sv[sv->n++] = copy;
}

/* Save 0-2, then every redirect target, once each. */
static void	fdsave_collect(t_shell *state, t_executable_node *exe,
				t_fdsave *sv, int floor)
{
	size_t	i;
	int		fd;

	i = 0;
	while (i < 3)
		fdsave_add(sv, (int)i++, floor, 0);
	i = 0;
	while (i < exe->redirs.len && exe->redirs.ctx)
	{
		fd = ((t_redir *)state->redirects.ctx)[
			*(int *)vec_idx(&exe->redirs, i++)].src_fd;
		fdsave_add(sv, fd, floor, is_resolver_scratch(state, exe, fd));
	}
}

/* Snapshot 0-2 and every redirect target.  Runs after the redirections
   are resolved and before any is applied, and links the frame into
   state->fd_frames so exit_clean can undo it.  `persist` (a bare `exec`)
   saves nothing: its redirections are meant to outlive the command. */
void	redir_save_begin(t_shell *state, t_executable_node *exe,
			t_fdsave *sv, int persist)
{
	sv->n = 0;
	sv->tgt = sv->itgt;
	sv->sv = sv->isv;
	sv->prev = state->fd_frames;
	sv->owner = getpid();
	state->fd_frames = sv;
	if (persist)
		return ;
	if (exe->redirs.len + 3 > FDSAVE_INLINE)
	{
		sv->tgt = xmalloc(sizeof(int) * (exe->redirs.len + 3) * 2);
		sv->sv = sv->tgt + exe->redirs.len + 3;
	}
	fdsave_collect(state, exe, sv, save_floor(state, exe));
}
