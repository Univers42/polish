/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   builtin_pwd.c                                      :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: dlesieur <dlesieur@student.42.fr>          +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/03 13:10:00 by dlesieur          #+#    #+#             */
/*   Updated: 2026/12/03 13:10:00 by dlesieur         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

/* pwd [-LP] (issue #365).

   `pwd` used to ignore its options and always print the cached directory.
   That stayed invisible while the cache was physical at startup; once the
   shell keeps the logical name it was started under (cwd_logical.c), a
   `pwd -P` that prints the logical path is simply wrong, so the two land
   together. */

#include "builtins_private.h"
#include "sys.h"

#define PWD_PHYSICAL 1
#define PWD_STORE 2
#define PWD_BAD_OPTION 4

/* Read the leading option words.  The last of -L and -P decides what is
   printed; any -P at all, even one a later -L overrides, makes bash --posix
   store the printed path in $PWD (PWD_STORE): `pwd -PL` prints the logical
   path and assigns it.  "--" ends the scan and operands are ignored as bash
   ignores them (`pwd oi` prints the directory).  An unknown letter is
   reported the way bash reports it. */
static int	pwd_flags(t_shell *state, t_vec argv)
{
	char	**av;
	size_t	i;
	size_t	j;
	int		flags;

	av = (char **)argv.ctx;
	flags = 0;
	i = 0;
	while (++i < argv.len && av[i][0] == '-' && av[i][1]
		&& ft_strcmp(av[i], "--"))
	{
		j = 0;
		while (av[i][++j])
		{
			if (av[i][j] != 'L' && av[i][j] != 'P')
				return (ft_eprintf("%s: pwd: -%c: invalid option\n"
						"pwd: usage: pwd [-LP]\n", state->ctx, av[i][j]),
					PWD_BAD_OPTION);
			flags &= ~PWD_PHYSICAL;
			if (av[i][j] == 'P')
				flags |= PWD_PHYSICAL | PWD_STORE;
		}
	}
	return (flags);
}

/* The path to print, as a fresh string.  The logical form is the cached
   directory rather than getcwd(): it avoids a syscall and still works when
   the directory has been deleted (the kernel would answer ENOENT); cd and
   pushd/popd keep the cache current.  -P asks the kernel, which resolves
   every symbolic link. */
static char	*pwd_directory(t_shell *state, int flags)
{
	if (flags & PWD_PHYSICAL)
		return (x_getcwd());
	if (state->cwd.ctx == NULL)
		return (NULL);
	return (ft_strdup((char *)state->cwd.ctx));
}

/* Assign the printed path to $PWD, the way bash --posix does after a -P.
     Not in the forkless $( ) path: `pwd` is on its allow-list
   (cmdsub_fast2.c) as a builtin that cannot touch shell state, and there the
   assignment would leak into the parent, where bash's forked child keeps it
   to itself (`x=$(pwd -P); echo $PWD` still prints the logical path).  The
   test is csf_inproc and not csf_depth, which is also raised in a forked
   $( ) or <( ) child: there the assignment is private and must happen
   (`x=$(pwd -P; echo $PWD)` prints the physical path twice).
     A readonly PWD is refused with bash's message and status 1; the path
   has already been printed, as in bash. */
static int	pwd_store(t_shell *state, const char *dir)
{
	if (state->csf_inproc)
		return (0);
	if (is_readonly_var(state, PWD))
		return (ft_eprintf("%s: %s: readonly variable\n", state->ctx, PWD),
			1);
	env_set(&state->env, env_create(ft_strdup(PWD), ft_strdup(dir), true));
	return (0);
}

int	builtin_pwd(t_shell *state, t_vec argv)
{
	int		flags;
	int		ret;
	char	*dir;

	flags = pwd_flags(state, argv);
	if (flags & PWD_BAD_OPTION)
		return (2);
	dir = pwd_directory(state, flags);
	if (!dir)
		return (ft_eprintf(PWD_ERR_CUR_DIR), (flags & PWD_PHYSICAL) != 0);
	ft_printf("%s\n", dir);
	ret = 0;
	if (flags & PWD_STORE)
		ret = pwd_store(state, dir);
	xfree(dir);
	return (ret);
}
