/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   cwd_logical.c                                      :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: dlesieur <dlesieur@student.42.fr>          +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/03 13:00:00 by dlesieur          #+#    #+#             */
/*   Updated: 2026/12/03 13:00:00 by dlesieur         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

/* The logical working directory a shell is started in (issue #365).

   getcwd() answers with the physical path.  A shell started in a directory
   reached through a symbolic link must keep the name it was given instead:
   POSIX has sh initialise PWD from the environment when that value is an
   absolute pathname of the current directory, and bash does.  macOS makes
   this the common case rather than a corner one -- /tmp, /var and /etc are
   all links into /private, so every shell started under /tmp reported
   /private/tmp where bash reports /tmp (26 golden cases on the first macOS
   run, none on Linux, where the suite's /tmp is a real directory). */

#include "shell.h"
#include <sys/stat.h>

/* True when `path` and "." are the same directory.  Comparing device and
   inode is what makes an inherited PWD trustworthy: a parent that changed
   directory after exporting it, or lied, fails here and is ignored. */
static bool	names_current_dir(const char *path)
{
	struct stat	named;
	struct stat	here;

	if (stat(path, &named) != 0 || stat(".", &here) != 0)
		return (false);
	return (named.st_dev == here.st_dev && named.st_ino == here.st_ino);
}

/**
 * @brief The inherited $PWD, when it is a valid logical name for the
 *        directory the shell was started in.
 *
 * Run once at startup, before the shell's own environment exists, which is
 * why it reads the process environment directly.  The value is canonicalised
 * textually ("." and ".." folded, links kept), as bash --posix does:
 * PWD=/tmp/. becomes /tmp, not /private/tmp.
 *
 * Both spellings are checked, because folding ".." as text can name another
 * directory than the kernel reaches: with lnk -> real/sub and the shell in
 * real, PWD=lnk/.. IS the current directory, but its folded form is the
 * parent of lnk.  Checking only the value as given and then storing the
 * folded one let a hostile environment make pwd, $PWD and a relative cd
 * disagree with where the shell really was.
 *
 * @return A fresh string on the active heap, or NULL when PWD is unset, not
 *         absolute, or names another directory; the caller then falls back
 *         to getcwd().
 */
char	*inherited_logical_cwd(void)
{
	const char	*pwd;
	char		*canon;

	pwd = getenv("PWD");
	if (!pwd || pwd[0] != '/' || !names_current_dir(pwd))
		return (NULL);
	canon = cd_canonicalize(pwd);
	if (canon && names_current_dir(canon))
		return (canon);
	return (xfree(canon), NULL);
}
