/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   loopback_table.c                                   :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: dlesieur <dlesieur@student.42.fr>          +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/05 00:00:00 by dlesieur          #+#    #+#             */
/*   Updated: 2026/12/05 00:00:00 by dlesieur         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

/* Test harness: each argv is "<0|1> <url>"; exits 1 if
   update_is_loopback(url) disagrees.  Linked with update_loopback.c and
   stubs of the four libft calls it needs, so it runs on every platform
   (the updater itself is Linux-only). */
#include <stdio.h>
#include <string.h>
#include "update.h"

t_size	ft_strlen(const char *s)
{
	return (strlen(s));
}

int	ft_strncmp(const char *s1, const char *s2, size_t n)
{
	return (strncmp(s1, s2, n));
}

int	ft_isdigit(int c)
{
	return (c >= '0' && c <= '9');
}

int	ft_eprintf(const char *str, ...)
{
	return ((void)str, 0);
}

int	main(int argc, char **argv)
{
	int	i;
	int	bad;

	i = 1;
	bad = 0;
	while (i < argc)
	{
		if (update_is_loopback(argv[i] + 2) != argv[i][0] - '0')
		{
			printf("MISMATCH want=%c url=%s\n", argv[i][0], argv[i] + 2);
			bad = 1;
		}
		i++;
	}
	return (bad);
}
