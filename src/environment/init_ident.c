/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   init_ident.c                                       :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: dlesieur <dlesieur@student.42.fr>          +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/03 14:10:00 by dlesieur          #+#    #+#             */
/*   Updated: 2026/12/03 14:10:00 by dlesieur         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "shell.h"
#include "env.h"
#include "libft.h"
#include "pal.h"

/* BASH_VERSION and BASH_VERSINFO as bash sets them; the sixth VERSINFO
   element is this machine's MACHTYPE.  arr_from_elems copies its elements,
   so the pal_machtype() string is freed once it returns. */
static void	set_version_vars(t_shell *state)
{
	char	*machine;

	if (!env_get(&state->env, "BASH_VERSION"))
		env_set(&state->env, env_create(ft_strdup("BASH_VERSION"),
				ft_strdup("5.2.0(1)-release"), false));
	if (!env_get(&state->env, "BASH_VERSINFO"))
	{
		machine = pal_machtype();
		env_set(&state->env, env_create(ft_strdup("BASH_VERSINFO"),
				arr_from_elems((char *[]){"5", "2", "0", "1",
					"release", machine}, 6, NULL), false));
		xfree(machine);
	}
}

/* Identity vars that describe the machine: OSTYPE, MACHTYPE, HOSTTYPE and
   the version arrays.  Only patched in when the parent left a gap; the
   pal_* result is owned by env_create and must not be freed here. */
void	set_bash_ident(t_shell *state)
{
	if (!env_get(&state->env, "OSTYPE"))
		env_set(&state->env, env_create(ft_strdup("OSTYPE"),
				pal_ostype(), false));
	if (!env_get(&state->env, "MACHTYPE"))
		env_set(&state->env, env_create(ft_strdup("MACHTYPE"),
				pal_machtype(), false));
	if (!env_get(&state->env, "HOSTTYPE"))
		env_set(&state->env, env_create(ft_strdup("HOSTTYPE"),
				pal_hosttype(), false));
	set_version_vars(state);
}
