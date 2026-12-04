/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   update_label.c                                     :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: dlesieur <dlesieur@student.42.fr>          +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/03 18:40:00 by dlesieur          #+#    #+#             */
/*   Updated: 2026/12/03 18:40:00 by dlesieur         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "brand.h"
#include "update.h"
#include <sys/utsname.h>

/* Append src to out in lower case. Asset names are lower case, and uname
   reports "Darwin"/"Linux". */
static void	append_lower(char *out, const char *src, size_t n)
{
	size_t	len;

	len = ft_strlen(out);
	while (*src && len + 1 < n)
	{
		out[len++] = ft_tolower((unsigned char)*src);
		src++;
	}
	out[len] = '\0';
}

/* Whether a release publishes a binary for this uname. Linux is answered by
   update_asset_name; macOS arm64 and x86_64 ship from 3.5.0 but the updater
   can't install them yet (#222), so they are listed here. */
static int	is_published(const struct utsname *u)
{
	if (ft_strcmp(u->sysname, "Darwin") != 0)
		return (0);
	return (ft_strcmp(u->machine, "arm64") == 0
		|| ft_strcmp(u->machine, "x86_64") == 0);
}

/* The platform this binary runs on, for `--version`. Equal to the updater's
   asset name when it has one, so Linux x86_64/aarch64 output is unchanged;
   otherwise "<brand>-<os>-<arch>" built from uname, with ", no published
   binary" when no release ships one, so a macOS build no longer claims to
   be a Linux one.
   Caveat: the os/arch strings are whatever uname reports ("arm64" on macOS,
   "aarch64" on Linux) and are not normalised. */
void	update_platform_label(char *out, size_t n)
{
	struct utsname	u;

	if (update_asset_name(out, n))
		return ;
	ft_strlcpy(out, BRAND_NAME "-", n);
	if (uname(&u) != 0)
		return ((void)ft_strlcat(out, "unknown, no published binary", n));
	append_lower(out, u.sysname, n);
	ft_strlcat(out, "-", n);
	append_lower(out, u.machine, n);
	if (!is_published(&u))
		ft_strlcat(out, ", no published binary", n);
}
