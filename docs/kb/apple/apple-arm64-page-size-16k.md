---
id: apple-arm64-page-size-16k
topic: libc
applies-to: macOS 13+ on arm64
status: verified
verified-on: 2026-12-03, macOS 27.2.1 (26B131), arm64
sources: getconf PAGESIZE; man 3 sysconf
verify: getconf PAGESIZE
affects: vendor/libft
issues: #215
---

The page size on Apple Silicon is 16384 bytes, not 4096. Intel Macs and
x86_64 Linux use 4096; arm64 Linux is usually 4096 but may be 16384 or
65536.

For the shell: anything that maps or aligns memory must ask
`sysconf(_SC_PAGESIZE)` at run time. This matters most to the `ft_malloc`
allocator in libft, whose source is not checked out by default, so its
behaviour with 16 KiB pages is not verified by this note.
