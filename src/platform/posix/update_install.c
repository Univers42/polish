/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   update_install.c                                   :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: marvin <marvin@student.42.fr>              +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/08/20 00:50:00 by marvin            #+#    #+#             */
/*   Updated: 2026/08/20 00:50:00 by marvin           ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "update.h"
#include "brand.h"
#include "helpers.h"
#include <stdlib.h>
#include <sys/stat.h>
#include <unistd.h>

/* The curl --proto value for `url`: https only, except a loopback test
   server (HELLISH_UPDATE_API in the update tests). */
static const char	*url_proto(const char *url)
{
	if (ft_strncmp(url, "http://127.0.0.1", 16) == 0
		|| ft_strncmp(url, "http://localhost", 16) == 0)
		return ("=http");
	return ("=https");
}

int	update_download(const char *url, const char *dest, long min)
{
	char		out[64];
	char		*argv[10];
	struct stat	st;

	argv[0] = "curl";
	argv[1] = "-fsSL";
	argv[2] = "--proto";
	argv[3] = (char *)url_proto(url);
	argv[4] = "--max-time";
	argv[5] = "60";
	argv[6] = "-o";
	argv[7] = (char *)dest;
	argv[8] = (char *)url;
	argv[9] = NULL;
	if (update_capture(argv, out, sizeof(out)) < 0)
		return (0);
	if (stat(dest, &st) != 0 || st.st_size < min)
		return (0);
	return (1);
}

static int	sha256_of(const char *path, char *out, size_t n)
{
	char		buf[256];
	char		*argv[4];
	size_t		i;

	argv[0] = "sha256sum";
	argv[1] = "--";
	argv[2] = (char *)path;
	argv[3] = NULL;
	if (update_capture(argv, buf, sizeof(buf)) <= 0)
		return (0);
	i = 0;
	while (buf[i] && buf[i] != ' ' && i + 1 < n)
	{
		out[i] = buf[i];
		i++;
	}
	out[i] = '\0';
	return (i == 64);
}

/* Download the published checksum straight into memory and read the hash
   out of it: no scratch file means no $TMPDIR to resolve, no predictable
   name, and nothing to unlink on any path out. Same transport rules as
   update_download (https only; plain http just for a loopback test
   server).
   Caveat: reads at most sizeof(buf) - 1 bytes; a .sha256 longer than that
   is truncated, which only matters if the hash is not the first field. */
static int	fetch_want(const char *url, char *want, size_t n)
{
	char	buf[256];
	char	*argv[10];
	size_t	i;

	argv[0] = "curl";
	argv[1] = "-fsSL";
	argv[2] = "--proto";
	argv[3] = (char *)url_proto(url);
	argv[4] = "--max-time";
	argv[5] = "60";
	argv[6] = "-o";
	argv[7] = "-";
	argv[8] = (char *)url;
	argv[9] = NULL;
	if (update_capture(argv, buf, sizeof(buf)) <= 0)
		return (0);
	i = 0;
	while (buf[i] && buf[i] != ' ' && buf[i] != '\t' && buf[i] != '\n'
		&& i + 1 < n)
	{
		want[i] = buf[i];
		i++;
	}
	want[i] = '\0';
	return (i == 64);
}

int	update_verify_sha(const char *tag, const char *asset, const char *file)
{
	char	url[1024];
	char	want[128];
	char	got[128];

	ft_strlcpy(url, asset, sizeof(url));
	ft_strlcat(url, ".sha256", sizeof(url));
	if (!update_asset_url(tag, url, url + 512, sizeof(url) - 512))
		return (-1);
	if (!fetch_want(url + 512, want, sizeof(want)))
		return (-1);
	if (!sha256_of(file, got, sizeof(got)))
		return (0);
	return (ft_strcmp(want, got) == 0);
}
