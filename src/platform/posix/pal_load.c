/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   pal_load.c                                         :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: dlesieur <dlesieur@student.42.fr>          +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/03 13:20:00 by dlesieur          #+#    #+#             */
/*   Updated: 2026/12/03 13:20:00 by dlesieur         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

/* The 1-minute load average without /proc (issue #344).

   The guard used to read /proc/loadavg, which only Linux has: on macOS the
   open failed and the guard was silently off.  getloadavg(3) exists on
   glibc, musl and Darwin, but glibc hides it under -D_XOPEN_SOURCE=700,
   which is how this tree is built on Linux, unless _DEFAULT_SOURCE is also
   defined.  It is defined here, for this one file; Darwin ignores it. */

#define _DEFAULT_SOURCE

#include <stdlib.h>

/* Returns the integer part of the 1-minute load average, or -1 when the
   system cannot report one. */
int	pal_load_1min(void)
{
	double	avg[1];

	if (getloadavg(avg, 1) != 1)
		return (-1);
	return ((int)avg[0]);
}
