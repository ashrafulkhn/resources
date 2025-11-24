#include <iostream>
#include <sys/ipc.h>
#include <sys/msg.h>
#include <sys/sem.h>
using namespace std;

struct msg_buffer {
    long msg_type;
    char msg_text[100];
};

void sem_wait(int semid) {
    struct sembuf sb = {0, -1, 0};
    semop(semid, &sb, 1);
}

int main() {
    key_t key_msg = ftok("msgfile", 65);
    key_t key_sem = ftok("semfile", 75);

    int msgid = msgget(key_msg, 0666);
    int semid = semget(key_sem, 1, 0666);

    // Wait for parent signal
    sem_wait(semid);

    msg_buffer message;
    msgrcv(msgid, &message, sizeof(message.msg_text), 1, 0);

    cout << "Child received: " << message.msg_text << endl;

    msgctl(msgid, IPC_RMID, NULL);
    semctl(semid, 0, IPC_RMID);

    return 0;
}
