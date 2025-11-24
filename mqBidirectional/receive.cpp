#include <iostream>
#include <sys/ipc.h>
#include <sys/msg.h>
#include <sys/sem.h>
#include <cstring>
using namespace std;

struct msg_buffer {
    long msg_type;
    char msg_text[100];
};

void sem_wait(int semid) {
    struct sembuf sb = {0, -1, 0};
    semop(semid, &sb, 1);
}

void sem_signal(int semid) {
    struct sembuf sb = {0, +1, 0};
    semop(semid, &sb, 1);
}

int main() {
    key_t k1 = ftok("q1", 65);
    key_t k2 = ftok("q2", 75);

    key_t s1 = ftok("s1", 85);
    key_t s2 = ftok("s2", 95);

    int q1 = msgget(k1, 0666);
    int q2 = msgget(k2, 0666);

    int sem1 = semget(s1, 1, 0666);
    int sem2 = semget(s2, 1, 0666);

    msg_buffer msg;

    // Wait for parent
    sem_wait(sem1);
    msgrcv(q1, &msg, sizeof(msg.msg_text), 1, 0);

    cout << "Child received: " << msg.msg_text << endl;

    // Send reply
    strcpy(msg.msg_text, "Hello Parent, message received!");
    msgsnd(q2, &msg, sizeof(msg.msg_text), 0);

    sem_signal(sem2);

    return 0;
}
