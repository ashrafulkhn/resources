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
    key_t k1 = ftok("q1", 65);  // parent -> child queue
    key_t k2 = ftok("q2", 75);  // child -> parent queue

    key_t s1 = ftok("s1", 85);  // sem for q1
    key_t s2 = ftok("s2", 95);  // sem for q2

    int q1 = msgget(k1, 0666 | IPC_CREAT);
    int q2 = msgget(k2, 0666 | IPC_CREAT);

    int sem1 = semget(s1, 1, 0666 | IPC_CREAT);
    int sem2 = semget(s2, 1, 0666 | IPC_CREAT);

    semctl(sem1, 0, SETVAL, 0);
    semctl(sem2, 0, SETVAL, 0);

    msg_buffer msg;
    msg.msg_type = 1;

    // Send to child
    strcpy(msg.msg_text, "Hello from Parent!");
    msgsnd(q1, &msg, sizeof(msg.msg_text), 0);
    cout << "Parent → Child: " << msg.msg_text << endl;

    sem_signal(sem1);

    // Wait for child reply
    sem_wait(sem2);
    msgrcv(q2, &msg, sizeof(msg.msg_text), 1, 0);

    cout << "Child → Parent: " << msg.msg_text << endl;

    msgctl(q1, IPC_RMID, NULL);
    msgctl(q2, IPC_RMID, NULL);
    semctl(sem1, 0, IPC_RMID);
    semctl(sem2, 0, IPC_RMID);

    return 0;
}
