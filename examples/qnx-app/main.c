#include <stdio.h>
#include <stdlib.h>
#include <sys/neutrino.h>
#include <sys/slog2.h>

int main(void) {
    int chid = ChannelCreate(0);
    if (chid == -1) return EXIT_FAILURE;
    slog2f(0, 0, SLOG2_INFO, "hello from QNX");
    printf("QNX channel %d ready\n", chid);
    ChannelDestroy(chid);
    return EXIT_SUCCESS;
}
