/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   conv.c                                             :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: marvin <marvin@student.42.fr>              +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/01/09 23:04:16 by marvin            #+#    #+#             */
/*   Updated: 2026/01/09 23:04:16 by marvin           ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

/* Conversion between the C-string "KEY=VALUE" format (what execve wants)
   and our internal t_env struct (key+value split, ownership flags).
   Called once at startup to bootstrap the env from the inherited envp[].
   Gotcha: every entry from envp IS exported by definition (that's what it
   means for a variable to be in the environment).  Shell-local variables
   added later carry exported=false. */

#include "env.h"
#include "libft.h"

/* Split "KEY=VALUE" on the '=' sign, duplicate both halves.
   The assert is an internal invariant now, not input validation: the one
   caller that feeds this untrusted strings (env_to_vec_env) filters the
   malformed ones out first. */
t_env	str_to_env(char *str)
{
	t_env	ret;
	char	*eq;
	size_t	keylen;

	eq = ft_strchr(str, '=');
	ft_assert(eq != 0);
	keylen = (size_t)(eq - str);
	ret.exported = true;
	ret.key = ft_strndup(str, keylen);
	ret.value = ft_strdup(eq + 1);
	return (ret);
}

/* Bootstrap a t_vec_env from the host's envp[].  IFS is force-set here
   (not exported) so word-splitting has a sane default even if the parent
   deliberately cleared it -- always, not only when the cwd is known: the
   two were under one `if` once, so a shell started in a deleted directory
   had no IFS, and a later `IFS=$saved` left it splitting on nothing
   (issue #381).  PWD is overridden with state->cwd, which
   init_cwd only took from the parent after checking it names this
   directory -- a parent that chdir'd after setting PWD would give us a
   stale value otherwise.
     An entry with no '=' or with an empty name is skipped (issue #380).
   envp[] is whatever the parent chose to pass to execve; nothing obliges
   it to be well formed.  Such an entry used to reach str_to_env's assert
   and kill the shell before it read a single command (SIGABRT with ASan,
   SIGSEGV at -O3) -- a login shell that any launcher could crash.  bash
   starts normally and does not import the entry. */
t_vec_env	env_to_vec_env(t_shell *state, char **envp)
{
	t_vec_env	ret;
	t_env		tmp;
	char		*eq;

	vec_init(&ret);
	ret.elem_size = sizeof(t_env);
	env_index_mark_dirty();
	while (*envp)
	{
		eq = ft_strchr(*envp, '=');
		if (eq && eq != *envp)
		{
			tmp = str_to_env(*envp);
			vec_push(&ret, &tmp);
		}
		envp++;
	}
	if (state->cwd.len)
		env_set(&ret, env_create(ft_strdup("PWD"),
				ft_strdup((char *)state->cwd.ctx), true));
	env_set(&ret, env_create(ft_strdup("IFS"),
			ft_strdup(" \t\n"), false));
	return (ret);
}
