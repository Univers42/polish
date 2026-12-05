/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   execute_builtin.c                                  :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: dlesieur <dlesieur@student.42.fr>          +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/01/22 15:11:14 by dlesieur          #+#    #+#             */
/*   Updated: 2026/01/27 16:38:09 by dlesieur         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "execution_private.h"
#include "ft_builtins.h"

void	exit_clean(t_shell *state, int code);

/* `exec` with no command word just applies its redirections; POSIX keeps them
   in effect for the rest of the shell, so those fds must NOT be restored.
   bash looks through `command` (`command exec 3<f` persists) but not through
   `builtin` (`builtin exec 3<f` is undone like any other builtin). */
static int	is_bare_exec(t_executable_cmd *cmd)
{
	char	**av;
	size_t	i;

	av = (char **)cmd->argv.ctx;
	i = 0;
	while (i + 1 < cmd->argv.len && ft_strcmp(av[i], "command") == 0)
		i++;
	return (i + 1 == cmd->argv.len && ft_strcmp(av[i], "exec") == 0);
}

/* Release the command, then honour POSIX's rule that a failing SPECIAL
   builtin aborts a non-interactive shell.  The verdict has to be taken
   while argv is still alive, so it happens before the frees and the exit
   after them -- exit_clean tears down the session and must not run with
   this command's memory still outstanding. */
static t_execution_state	finish_builtin(t_shell *state,
		t_executable_cmd *cmd, t_executable_node *exe, int status)
{
	bool	fatal;

	fatal = strict_builtin_failed(state, cmd, status);
	procsub_close_fds_parent(state);
	free_executable_cmd(state, *cmd);
	free_executable_node(state, exe);
	if (fatal)
		exit_clean(state, status);
	return (res_status(status));
}

/* Run a builtin IN THE PARENT process (the only way its side effects --
   cd, export, read, set -- reach the caller).  The redirection dance is:
   save the redirected fds, redirect, run, restore.  The persist flag skips
   both save and restore for a bare `exec`: that command's whole point is to keep
   the redirections alive, so restoring them would undo the effect.
   Pre-assignments (NAME=val before the command) are applied temporarily
   around the call and rolled back by restore_temp_assigns so they don't
   pollute the environment after the builtin returns. */
t_execution_state	execute_builtin_cmd_fg(t_shell *state,
								t_executable_cmd *cmd,
								t_executable_node *exe)
{
	t_fdsave	sv;
	int			status;
	int			persist;
	int			need;
	t_vec		saves;

	persist = is_bare_exec(cmd);
	need = prep_redir(state, exe, &sv, persist);
	update_underscore_var(state, cmd);
	saves = apply_temp_assigns(state, &cmd->pre_assigns);
	status = builtin_func(state, ((char **)(cmd->argv.ctx))[0])(state,
			cmd->argv);
	restore_temp_assigns(state, &saves);
	if (need)
		redir_save_end(state, &sv);
	return (finish_builtin(state, cmd, exe, status));
}
