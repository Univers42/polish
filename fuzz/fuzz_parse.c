/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   fuzz_parse.c                                       :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: marvin <marvin@student.42.fr>              +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/05 00:00:00 by marvin            #+#    #+#             */
/*   Updated: 2026/12/05 00:00:00 by marvin           ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

/* libFuzzer target: arbitrary bytes through the production lexer, heredoc
   splitter, keyword reclassifier, parser and word reparser -- the path
   `hellish --debug=parser -c` takes -- and never the executor.

   Fidelity: mirrors try_parse_tokens() (src/infrastructure/input_utils4.c)
   minus alias expansion and the line reader. The first input byte selects
   the dialect (odd = zsh) so one corpus covers both grammars; the rest is
   the script text.

   Caveat: execution, expansion, aliases and interactive input are not
   reached, so bugs there are invisible. A tree is only built when the
   tokenizer reports the input complete, as in production; incomplete input
   exercises the lexer alone. */

#include "shell.h"
#include "parser.h"
#include "lexer.h"
#include "parena.h"
#include "redir.h"
#include "helpers.h"
#include "env.h"
#include "sh_input.h"
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

void		reclassify_keywords(t_deque_tok *tokens, bool zsh);

static t_shell	g_shell;

/* Minimal t_shell, a subset of on(): zeroed state and the context name the
   diagnostics read. Signals, tty, history, rc files and job control are
   deliberately not touched. Static because libFuzzer calls the entry point
   with no user pointer. */
int	LLVMFuzzerInitialize(int *argc, char ***argv)
{
	(void)argc;
	(void)argv;
	g_shell = shell_init();
	g_shell.ctx = ft_strdup("fuzz");
	g_shell.dft_ctx = ft_strdup("fuzz");
	g_shell.pid = ft_strdup("1");
	g_shell.metinp = INP_ARG;
	g_shell.rl.buff.elem_size = 1;
	g_shell.rl.edit_mode = 1;
	return (0);
}

/* Heredoc bodies are split off before tokenising, exactly as the REPL does,
   and handed to the parser through hd_src. Returns the text the tokenizer
   should see. */
static char	*split_for_tokens(t_shell *state, char *text)
{
	char	*stripped;
	char	*bodies;

	xfree(state->hd_src);
	xfree(state->hd_stripped);
	state->hd_src = NULL;
	state->hd_stripped = NULL;
	state->hd_pos = 0;
	if (!ft_strnstr(text, "<<", ft_strlen(text))
		|| !split_heredocs(text, &stripped, &bodies))
		return (text);
	state->hd_src = bodies;
	state->hd_stripped = stripped;
	state->hd_stripped_len = ft_strlen(stripped);
	return (stripped);
}

/* One iteration. Everything allocated here is released before returning so
   LeakSanitizer only reports real leaks, not per-run residue. */
static void	parse_one(t_shell *state, char *text)
{
	t_deque_tok	tt;
	t_parser	parser;

	parser = (t_parser){.res = RES_INIT};
	vec_init(&parser.parse_stack);
	parser.parse_stack.elem_size = sizeof(int);
	tt = (t_deque_tok){0};
	deque_init(&tt.deqtok, 100, sizeof(t_ltoken));
	text = split_for_tokens(state, text);
	if (!tokenizer(text, &tt))
	{
		reclassify_keywords(&tt, zsh_mode(state));
		parena_on(true);
		state->tree = parse_tokens(state, &parser, &tt);
		parena_on(false);
		if (parena()->attached || parser.res != RES_OK)
			free_ast(&state->tree);
		state->tree = (t_ast_node){0};
	}
	xfree(parser.parse_stack.ctx);
	xfree(tt.deqtok.buff);
	parena_reset();
}

int	LLVMFuzzerTestOneInput(const uint8_t *data, size_t size)
{
	char	*text;

	if (size < 1 || size > 65536)
		return (0);
	text = malloc(size);
	if (!text)
		return (0);
	memcpy(text, data + 1, size - 1);
	text[size - 1] = '\0';
	zsh_mode_swap(&g_shell, data[0] & 1);
	parse_one(&g_shell, text);
	free(text);
	return (0);
}
