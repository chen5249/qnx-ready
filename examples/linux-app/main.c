#include <sys/epoll.h>
#include <sys/timerfd.h>
#include <pthread.h>
#include <stdio.h>

int main(void) {
    int ep = epoll_create1(0);
    int tfd = timerfd_create(CLOCK_MONOTONIC, 0);
    printf("linux-only demo ep=%d tfd=%d\n", ep, tfd);
    return 0;
}
