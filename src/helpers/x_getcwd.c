/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   x_getcwd.c                                         :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: dlesieur <dlesieur@student.42.fr>          +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/06/06 00:00:00 by dlesieur          #+#    #+#             */
/*   Updated: 2026/06/06 00:00:00 by dlesieur         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "shell.h"
#include "sys.h"
#include "libft.h"
#include <unistd.h>
#include <stdlib.h>

/* getcwd(NULL, 0) hands back a libc-malloc'd buffer; copy it onto the active
   heap (ft_strdup -> fn_malloc) and libc-free the original, so every cwd
   pointer the shell stores or xfree()s lives on the same heap as the rest of
   its memory. Without this, a getcwd buffer escaping into a struct (e.g. the
   dir stack) and later xfree()d would corrupt ft_malloc at SAFE=0. Returns
   NULL when the cwd is unavailable. */
char	*x_getcwd(void)
{
	char	*raw;
	char	*dup;

	raw = getcwd(NULL, 0);
	if (!raw)
		return (NULL);
	dup = ft_strdup(raw);
	free(raw);
	return (dup);
}

/* The directory to SHOW the user: the shell's logical cwd (state->cwd, what
   `pwd` prints and `cd` maintains), or the kernel's answer when the shell
   does not know.  Prompts called getcwd() directly and so showed the
   physical path: on macOS, where /tmp, /var and /etc are links into
   /private, a prompt in a directory under $HOME=/var/folders/... printed
   /private/var/folders/... instead of ~, where bash prints ~ (issue #374).
   Returns false when the path is unknown or does not fit in buf. */
bool	logical_cwd(t_shell *state, char *buf, size_t n)
{
	if (state && state->cwd.len && ((char *)state->cwd.ctx)[0])
		return (ft_strlcpy(buf, (char *)state->cwd.ctx, n) < n);
	return (getcwd(buf, n) != NULL);
}
