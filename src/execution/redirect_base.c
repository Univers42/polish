/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   redirect_base.c                                   :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: dlesieur <dlesieur@student.42.fr>          +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/05 00:00:00 by dlesieur          #+#    #+#             */
/*   Updated: 2026/12/05 00:00:00 by dlesieur         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "execution_private.h"

/* Walk the AST_COMMAND's children from index 1 onward (index 0 is the
   actual command); every child must be an AST_REDIRECT.  We resolve each
   redirect to a concrete t_redir (file open, dup target, heredoc fd) via
   redirect_from_ast_redir and push its index into exe->redirs.  The
   indices rather than the t_redir structs are stored so the redirect
   table lives in one place (state->redirects) and children can share an
   entry if the same redirect appears twice.  The redirs vec is created
   lazily on first use: an exe inherited from an enclosing command may
   already carry redirect indices we must append to, never clobber.
   While they resolve, state->pending_redirs points at the indices so far:
   nothing is applied until all of them are, so `cmd 5<f <&5` has to learn
   from that list, not from the shell's own fd table, that 5 will be open. */
static int	collect_loop(t_shell *state, t_executable_node *exe)
{
	size_t		i;
	t_ast_node	*curr;
	int			redir_idx;

	if (!exe->redirs.ctx)
	{
		vec_init(&exe->redirs);
		exe->redirs.elem_size = sizeof(int);
	}
	i = 0;
	state->pending_redirs = &exe->redirs;
	while (++i < exe->node->children.len)
	{
		curr = vec_idx(&exe->node->children, i);
		ft_assert(curr->node_type == AST_REDIRECT);
		if (redirect_from_ast_redir(state, curr, &redir_idx))
		{
			report_here_failure(state, &exe->redirs);
			return (state->pending_redirs = NULL, AMBIGUOUS_REDIRECT);
		}
		vec_push_int(&exe->redirs, redir_idx);
	}
	state->pending_redirs = NULL;
	return (0);
}

/* Resolve a compound command's redirects with its pipe ends as the base the
   here-document failure report maps fds 0 and 1 to (see fd_after).  Caveat:
   the report only knows the pipe ends, not an enclosing command's own
   redirects. */
int	collect_redirects_from_ast(t_shell *state, t_executable_node *exe)
{
	int	base[2];
	int	rc;

	base[0] = exe->infd;
	base[1] = exe->outfd;
	here_base_swap(state, &base[0], &base[1]);
	rc = collect_loop(state, exe);
	here_base_swap(state, &base[0], &base[1]);
	return (rc);
}

/* Expand a simple command with the same base fds: its redirects are
   resolved before set_up_redirection dup2s the pipe ends, so `2>&1` must
   report into the pipe, not the shell's own stdout. */
int	expand_simple_based(t_shell *state, t_executable_node *exe,
		t_executable_cmd *cmd)
{
	int	base[2];
	int	rc;

	base[0] = exe->infd;
	base[1] = exe->outfd;
	here_base_swap(state, &base[0], &base[1]);
	rc = expand_simple_command(state, exe->node, cmd, &exe->redirs);
	here_base_swap(state, &base[0], &base[1]);
	return (rc);
}
