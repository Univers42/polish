/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   tmp_dir.c                                          :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: dlesieur <dlesieur@student.42.fr>          +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/04 00:00:00 by dlesieur          #+#    #+#             */
/*   Updated: 2026/12/04 00:00:00 by dlesieur         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "libft.h"
#include "sys.h"
#include "shell.h"
#include "helpers.h"
#include <limits.h>
#include <sys/stat.h>
#include <unistd.h>

char	*env_expand(t_shell *state, char *key);

/* Where the shell's scratch files live, decided as bash's get_tmpdir()
   does: $TMPDIR is used only when it is an absolute path no longer than
   PATH_MAX naming a directory the process can write into and search;
   anything else (unset, empty, relative, missing, a file, read-only,
   over-long) falls back to TMP_DIR. An unusable $TMPDIR degrades to /tmp
   instead of failing the herestring / $(..) / fc that needed a scratch
   file, which is what bash prints too.
   Caveat: checked at call time; the directory can still vanish or change
   mode before mkostemp runs, which then fails normally. */
const char	*tmp_dir_valid(const char *dir)
{
	struct stat	st;

	if (!dir || dir[0] != '/' || ft_strlen(dir) > PATH_MAX)
		return (TMP_DIR);
	if (stat(dir, &st) != 0 || !S_ISDIR(st.st_mode))
		return (TMP_DIR);
	if (access(dir, W_OK | X_OK) != 0)
		return (TMP_DIR);
	return (dir);
}

/* The in-shell flavour: bash reads the shell VARIABLE (get_string_value),
   so `TMPDIR=x` assigned inside the script counts, exported or not,
   which getenv() never sees. The pointer is borrowed: TMP_DIR or the
   variable's value, valid until the next assignment to TMPDIR. */
const char	*tmp_dir(t_shell *state)
{
	return (tmp_dir_valid(env_expand(state, "TMPDIR")));
}
