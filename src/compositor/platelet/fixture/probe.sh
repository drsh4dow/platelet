#!/bin/sh
# Writes down all that a started process is given besides its words.
echo "group $(($(cut -d ' ' -f 5 /proc/$$/stat) - $$)) session $(($(cut -d ' ' -f 6 /proc/$$/stat) - $$))"
/usr/bin/grep -E '^(Umask|Sig[PBIC]|Shd|Cap|NoNewPrivs|Seccomp|Uid|Gid|Groups|PPid|THP|Cpus_allowed)' /proc/$$/status
cat /proc/$$/limits /proc/$$/oom_score_adj
cut -d ' ' -f 18,19,40,41 /proc/$$/stat
# Not in $(..): its pipe would be among them.
for one in cwd root fd/0 fd/1 fd/2 fd/3 fd/4 fd/5 fd/6 fd/7 fd/8 fd/9 fd/10 fd/11 fd/12 fd/13; do printf "%s " "$one"; readlink /proc/$$/$one || echo; done
/usr/bin/od -An -c /proc/$$/environ
/usr/bin/od -An -c /proc/$$/cmdline
