#include <iostream>
#include <sys/ipc.h>
#include <sys/shm.h>
#include <sys/sem.h>
#include <cstring>
using namespace std;

void sem_signal(int semid) {
    struct sembuf sb = {0, +1, 0};
    semop(semid, &sb, 1);
}

int main() {
    key_t shm_key = ftok("shmfile", 65);
    key_t sem_key = ftok("semfile", 75);

    int shmid = shmget(shm_key, 1024, 0666 | IPC_CREAT);
    int semid = semget(sem_key, 1, 0666 | IPC_CREAT);

    semctl(semid, 0, SETVAL, 0); // semaphore initially 0

    char *data = (char *)shmat(shmid, NULL, 0);

    // Write message into shared memory
    strcpy(data, "Hello from Parent via Shared Memory!");
    cout << "Parent wrote: " << data << endl;

    // Notify child
    sem_signal(semid);

    shmdt(data);
    return 0;
}
