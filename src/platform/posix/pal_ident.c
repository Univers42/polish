/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   pal_ident.c                                        :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: dlesieur <dlesieur@student.42.fr>          +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/03 14:10:00 by dlesieur          #+#    #+#             */
/*   Updated: 2026/12/03 14:10:00 by dlesieur         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

/* The machine as bash names it (issue #218).

   bash fills OSTYPE, MACHTYPE and HOSTTYPE from the triplet its configure
   script computed, so a bash built on the host is the reference:

     Darwin            HOSTTYPE cpu     OSTYPE darwin<release>
                       MACHTYPE cpu-apple-darwin<release>
     else, x86_64      HOSTTYPE x86_64  OSTYPE linux-gnu
                       MACHTYPE x86_64-pc-linux-gnu
     else              HOSTTYPE cpu     OSTYPE linux-gnu
                       MACHTYPE cpu-unknown-linux-gnu

   <release> is uname's, and cpu is uname's machine except that bash spells
   Apple's arm64 as aarch64.  These were the literals linux-gnu and
   x86_64-pc-linux-gnu, on every machine.

   Caveat: every non-Darwin system is reported as linux-gnu, so on a musl
   system (Alpine) bash says linux-musl and this does not; it was already
   wrong there before this change.
   Caveat: bash freezes the release at build time and this reads it at run
   time, so after a kernel update the two differ until bash is rebuilt. */

#include "shell.h"
#include "pal.h"
#include <sys/utsname.h>

/* On uname failure, fall back to the "otherwise, x86_64" row: a non-Darwin
   system whose CPU is x86_64. */
static void	load_uname(struct utsname *u)
{
	if (uname(u) != 0)
	{
		ft_strlcpy(u->sysname, "Linux", sizeof(u->sysname));
		ft_strlcpy(u->release, "", sizeof(u->release));
		ft_strlcpy(u->machine, "x86_64", sizeof(u->machine));
	}
}

/* bash spells arm64 as aarch64; every other machine is reported verbatim. */
static char	*cpu_str(const char *machine)
{
	if (ft_strcmp(machine, "arm64") == 0)
		return (ft_strdup("aarch64"));
	return (ft_strdup(machine));
}

char	*pal_hosttype(void)
{
	struct utsname	u;

	load_uname(&u);
	return (cpu_str(u.machine));
}

char	*pal_ostype(void)
{
	struct utsname	u;
	char			*res;

	load_uname(&u);
	if (ft_strcmp(u.sysname, "Darwin") == 0)
		res = ft_strjoin("darwin", u.release);
	else
		res = ft_strdup("linux-gnu");
	return (res);
}

char	*pal_machtype(void)
{
	struct utsname	u;
	char			*cpu;
	char			*res;
	char			*tmp;

	load_uname(&u);
	cpu = cpu_str(u.machine);
	if (ft_strcmp(u.sysname, "Darwin") == 0)
	{
		tmp = ft_strjoin(cpu, "-apple-darwin");
		res = ft_strjoin(tmp, u.release);
		xfree(tmp);
	}
	else if (ft_strcmp(cpu, "x86_64") == 0)
		res = ft_strdup("x86_64-pc-linux-gnu");
	else
		res = ft_strjoin(cpu, "-unknown-linux-gnu");
	xfree(cpu);
	return (res);
}
