#!/bin/sh
# Adds Platelet to Omarchy's login screen and takes it away again, in greetd's configuration.
. "$(dirname "$0")/install_testing.sh"

# As omarchy-system-login writes it.
config() {
    mkdir -p "$root/etc/greetd"
    printf '%s\n' '# The login screen and autologin, written by omarchy-system-login: run it' '[terminal]' 'vt = 1' '' '[default_session]' \
        "command = \"$1\"" 'user = "greeter"' '' '[initial_session]' 'command = "/usr/share/omarchy/default/splash/login-session"' 'user = "a"' > "$root/etc/greetd/config.toml"
    chmod 640 "$root/etc/greetd/config.toml"
    cp -p "$root/etc/greetd/config.toml" "$work/config"
}
same() { cmp -s "$work/config" "$root/etc/greetd/config.toml" && [ "$(stat -c %a "$root/etc/greetd/config.toml")" = 640 ]; }
splash=/usr/share/omarchy/default/splash/greeter
for command in "$splash a" "$splash"; do
    root=$work/omarchy; config "$command"
    run
    check "Omarchy's login screen finds our files first" [ "$(diff "$work/config" "$root/etc/greetd/config.toml")" = "6c6
< command = \"$command\"
---
> command = \"env PATH=/usr/lib/platelet/omarchy:\$PATH $command\"" ]
    check "and people read that it takes a restart" says "Restart the computer once"
    cp -p "$root/etc/greetd/config.toml" "$work/offered"
    run
    check "an update changes nothing about it" cmp -s "$work/offered" "$root/etc/greetd/config.toml"
    check "and asks for no restart" no says "Restart"
    DESTDIR=$root "$root/usr/lib/platelet/install.sh" > "$work/said" 2>&1; got=$?
    check "the installed one installs nothing" ended 1
    DESTDIR=$root "$root/usr/lib/platelet/install.sh" remove > "$work/said" 2>&1; got=$?
    check "the installed one removes" ended 0
    check "and everything is as before" same
    check "without a trace" [ "$(all)" = ./etc/greetd/config.toml ]
    rm -rf "$root"
done
root=$work/omarchy; config "$splash a"; run
printf '\n[general]\nrunfile = "/run/x"\n' | tee -a "$work/config" >> "$root/etc/greetd/config.toml"
rm -r "$root/usr"
run remove
check "a configuration that changed since is only freed of ours, also when our files are gone" same
for command in "tuigreet --cmd sway" "$splash-of-mine a" "env A=1 $splash a"; do
    root=$work/other; config "$command"; run
    check "the login screen \`$command\` stays as it is" same
    check "and it is said to list Platelet itself" says "in your login manager"
    run remove
    check "also when Platelet is removed" same
    rm -rf "$root"
done
root=$work/linked; config "$splash a"; mv "$root/etc/greetd/config.toml" "$root/elsewhere"; ln -s ../../elsewhere "$root/etc/greetd/config.toml"
run
check "a configuration behind a link stays as it is" [ -L "$root/etc/greetd/config.toml" ] && check "and so does the link" cmp -s "$work/config" "$root/elsewhere"
root=$work/shut; config "$splash a"; chmod u-w "$root/etc/greetd"
run
chmod u+w "$root/etc/greetd"
check "a configuration that can't be written stays whole" same
check "and it is said how to go on" says "Run ./install.sh again"
run
check "which is enough" grep -q "^command = \"env " "$root/etc/greetd/config.toml"
exit $failed
