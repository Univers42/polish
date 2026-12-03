/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   ai_guard.c                                         :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: dlesieur <dlesieur@student.42.fr>          +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/07/06 00:00:00 by dlesieur          #+#    #+#             */
/*   Updated: 2026/07/06 00:00:00 by dlesieur         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "ai.h"
#include "pal.h"
#include <unistd.h>

/* 1 when the machine is already busy (1-min loadavg >= 3/4 of the cores):
   background AI work (tip refresh) must not pile an inference burst on top of
   a compile or test run -- that is exactly the "commands suddenly take time
   to output" complaint. Uses pal_load_1min(); an unknown load reports busy=0
   so AI still works where the system cannot say. */
int	ai_load_high(void)
{
	int		load;
	long	cores;

	load = pal_load_1min();
	if (load < 0)
		return (0);
	cores = sysconf(_SC_NPROCESSORS_ONLN);
	if (cores < 1)
		cores = 1;
	return (load >= (cores * 3) / 4);
}
