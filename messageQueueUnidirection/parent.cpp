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

// Semaphore operations
void sem_wait(int semid) {
    struct sembuf sb = {0, -1, 0};
    semop(semid, &sb, 1);
}

void sem_signal(int semid) {
    struct sembuf sb = {0, +1, 0};
    semop(semid, &sb, 1);
}

int main() {
    key_t key_msg = ftok("msgfile", 65);
    key_t key_sem = ftok("semfile", 75);

    int msgid = msgget(key_msg, 0666 | IPC_CREAT);
    int semid = semget(key_sem, 1, 0666 | IPC_CREAT);

    semctl(semid, 0, SETVAL, 0); // semaphore initially 0

    msg_buffer message;
    message.msg_type = 1;
    strcpy(message.msg_text, "Hello Child Process from Parent!");

    // Send message
    msgsnd(msgid, &message, sizeof(message.msg_text), 0);
    cout << "Parent sent: " << message.msg_text << endl;

    // Signal child to read
    sem_signal(semid);

    return 0;
}
