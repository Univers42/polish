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

/* True when `url` is plain http to the loopback host `host` itself: the
   host must end right after the name (`/`, `:` or end of string), so
   `http://localhost.evil.example` is not a loopback test server. */
static int	loopback_host(const char *url, const char *host)
{
	size_t	len;

	len = ft_strlen(host);
	if (ft_strncmp(url, "http://", 7) != 0
		|| ft_strncmp(url + 7, host, len) != 0)
		return (0);
	return (url[7 + len] == '\0' || url[7 + len] == '/'
		|| url[7 + len] == ':');
}

/* The plain-http exception for the update tests' local server
   (HELLISH_UPDATE_API / _DL); every other URL must be https.
   Caveat: userinfo (`http://localhost@evil.example`) is not parsed, but
   it fails the host check because `@` is none of `/`, `:`, NUL. */
int	update_is_loopback(const char *url)
{
	if (loopback_host(url, "127.0.0.1"))
		return (1);
	return (loopback_host(url, "localhost"));
}
