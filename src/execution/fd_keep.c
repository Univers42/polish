/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   fd_keep.c                                          :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: dlesieur <dlesieur@student.42.fr>          +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/04 00:00:00 by dlesieur          #+#    #+#             */
/*   Updated: 2026/12/04 00:00:00 by dlesieur         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "execution_private.h"
#include "sys.h"
#include <errno.h>
#include <fcntl.h>
#include <string.h>

/* A scratch-file backing (heredoc / herestring >= 64 KiB) is opened
   O_CLOEXEC.  When its number already IS the redirect target the dup2
   is skipped, so nothing else clears the flag and an exec'd child
   would lose `3<<< "$big"`.  dup2 clears it on the other path; this
   does the same here.  A failed fcntl is reported: the redirect would
   silently vanish across exec. */
void	keep_across_exec(int fd)
{
	int	flags;

	flags = fcntl(fd, F_GETFD);
	if (flags < 0 || fcntl(fd, F_SETFD, flags & ~FD_CLOEXEC) < 0)
		ft_eprintf("%s: fcntl: %s\n", NAME, strerror(errno));
}
