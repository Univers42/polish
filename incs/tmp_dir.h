/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   tmp_dir.h                                          :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: dlesieur <dlesieur@student.42.fr>          +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/04 00:00:00 by dlesieur          #+#    #+#             */
/*   Updated: 2026/12/04 00:00:00 by dlesieur         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#ifndef TMP_DIR_H
# define TMP_DIR_H

# include "shell.h"
# include <stddef.h>

/* Scratch files honouring $TMPDIR the way bash does
   (src/helpers/tmp_dir.c, tmp_mkstemp.c). */
const char	*tmp_dir_valid(const char *dir);
const char	*tmp_dir(t_shell *state);
int			tmp_mkstemp(const char *dir, char *buf, size_t cap,
				const char *name);
char		*tmp_mkstemp_heap(const char *dir, const char *name, int *fd);
void		tmp_here_error(t_shell *state, int fd, int err);

#endif
