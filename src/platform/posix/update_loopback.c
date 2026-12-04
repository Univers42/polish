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

/* True when `url` starts with the loopback origin `origin`
   ("http://127.0.0.1") and the host ends right there (`/`, `:` or end of
   string), so `http://localhost.evil.example` is not a loopback server. */
static int	loopback_origin(const char *url, const char *origin)
{
	size_t	len;

	len = ft_strlen(origin);
	if (ft_strncmp(url, origin, len) != 0)
		return (0);
	return (url[len] == '\0' || url[len] == '/' || url[len] == ':');
}

/* The plain-http exception for the update tests' local server
   (HELLISH_UPDATE_API / _DL); every other URL must be https.
   Caveat: userinfo (`http://localhost@evil.example`) is not parsed, but
   it fails the host check because `@` is none of `/`, `:`, NUL. */
int	update_is_loopback(const char *url)
{
	if (loopback_origin(url, "http://127.0.0.1"))
		return (1);
	return (loopback_origin(url, "http://localhost"));
}
