// A module with the manners of real ones. Its rules name what it does: a finger reader that waits, words of its own, one
// question or two, and work that never ends. The right answers are "correct horse" and then "1234".
#include <signal.h>
#include <string.h>
#include <sys/signalfd.h>
#include <unistd.h>
#include <security/pam_modules.h>

static int say(pam_handle_t *h, int style, const char *words, char **answer) {
    const struct pam_conv *c;
    const struct pam_message m = {style, words}, *list[1] = {&m};
    struct pam_response *r = NULL;
    if (pam_get_item(h, PAM_CONV, (const void **)&c) != PAM_SUCCESS) return PAM_CONV_ERR;
    int code = c->conv(1, list, &r, c->appdata_ptr);
    if (code == PAM_SUCCESS && answer) *answer = r->resp;
    return code;
}

static int asks(pam_handle_t *h, int style, const char *question, const char *right) {
    char *typed = NULL;
    if (say(h, style, question, &typed) != PAM_SUCCESS || !typed) return PAM_CONV_ERR;
    return strcmp(typed, right) ? PAM_AUTH_ERR : PAM_SUCCESS;
}

int pam_sm_authenticate(pam_handle_t *h, int flags, int count, const char **words) {
    int code = PAM_SUCCESS;
    for (int i = 0; i < count && code == PAM_SUCCESS; i++) {
        if (!strcmp(words[i], "wakes")) sleep(2);
        if (!strcmp(words[i], "finger")) {
            sigset_t stop;
            struct signalfd_siginfo told;
            sigemptyset(&stop);
            sigaddset(&stop, SIGINT);
            int fd = signalfd(-1, &stop, 0);
            say(h, PAM_TEXT_INFO, "Put your finger on the reader", NULL);
            if (read(fd, &told, sizeof told) < 0) return PAM_SYSTEM_ERR;
            close(fd);
        }
        if (!strcmp(words[i], "says")) code = say(h, PAM_TEXT_INFO, "The reader is being cleaned", NULL);
        if (!strcmp(words[i], "warns")) code = say(h, PAM_ERROR_MSG, "Your password ends in 3 days", NULL);
        if (!strcmp(words[i], "password")) code = asks(h, PAM_PROMPT_ECHO_OFF, "Password: ", "correct horse");
        if (!strcmp(words[i], "code")) code = asks(h, PAM_PROMPT_ECHO_ON, "Code: ", "1234");
        // Something that a module leaves behind, and that holds what it inherited.
        if (!strcmp(words[i], "leaves") && fork() == 0) { sleep(1000); _exit(0); }
        if (!strcmp(words[i], "hangs") && access("/run/hang", F_OK) == 0) for (;;) pause();
    }
    return code;
}

int pam_sm_setcred(pam_handle_t *h, int flags, int count, const char **words) { return PAM_SUCCESS; }
int pam_sm_acct_mgmt(pam_handle_t *h, int flags, int count, const char **words) { return PAM_SUCCESS; }
