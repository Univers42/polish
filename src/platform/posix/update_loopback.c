/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   update_loopback.c                                  :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: dlesieur <dlesieur@student.42.fr>          +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/04 00:00:00 by dlesieur          #+#    #+#             */
/*   Updated: 2026/12/04 00:00:00 by dlesieur         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "update.h"
#include "libft.h"

/* True when `rest` (what follows the host) is the end of the URL, a path,
   or `:` plus one or more digits and then the end or a path.  Anything
   else (`@`, `?`, `#`, a backslash, an empty or non-numeric port) could
   make curl read the loopback name as userinfo:
   `localhost:8080@evil.example` connects to evil.example. */
static int	rest_is_port_and_path(const char *rest)
{
	if (*rest == '\0' || *rest == '/')
		return (1);
	if (*rest != ':')
		return (0);
	rest++;
	if (!ft_isdigit(*rest))
		return (0);
	while (ft_isdigit(*rest))
		rest++;
	return (*rest == '\0' || *rest == '/');
}

/* True when `url` starts with the loopback origin `origin`
   ("http://127.0.0.1") and the authority ends right after an optional
   numeric port, so `http://localhost.evil.example` is not a loopback
   server. */
static int	loopback_origin(const char *url, const char *origin)
{
	size_t	len;

	len = ft_strlen(origin);
	if (ft_strncmp(url, origin, len) != 0)
		return (0);
	return (rest_is_port_and_path(url + len));
}

/* The plain-http exception for the update tests' local server
   (HELLISH_UPDATE_API / _DL); every other URL must be https.
   Caveat: a prefix grammar, not a URL parser: only
   `origin[:digits][/...]` passes.  It also refuses some legal URLs
   (`http://localhost?x`, bracketed IPv6 loopback, a trailing-dot host),
   always in the safe direction; use https for those. */
int	update_is_loopback(const char *url)
{
	if (loopback_origin(url, "http://127.0.0.1"))
		return (1);
	return (loopback_origin(url, "http://localhost"));
}

/* The curl --proto value for `url`: https only, except a loopback test
   server (HELLISH_UPDATE_API / _DL in the update tests).  Every update
   curl call takes it, so no URL, API or download, gets plain http from a
   hostile environment variable. */
const char	*update_url_proto(const char *url)
{
	if (update_is_loopback(url))
		return ("=http");
	return ("=https");
}
