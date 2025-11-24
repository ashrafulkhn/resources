#include <iostream>
#include <sys/ipc.h>
#include <sys/shm.h>
#include <sys/sem.h>
using namespace std;

void sem_wait(int semid) {
    struct sembuf sb = {0, -1, 0};
    semop(semid, &sb, 1);
}

int main() {
    key_t shm_key = ftok("shmfile", 65);
    key_t sem_key = ftok("semfile", 75);

    int shmid = shmget(shm_key, 1024, 0666);
    int semid = semget(sem_key, 1, 0666);

    // Wait for parent
    sem_wait(semid);

    char *data = (char *)shmat(shmid, NULL, 0);

    cout << "Child read: " << data << endl;

    shmdt(data);
    shmctl(shmid, IPC_RMID, NULL);
    semctl(semid, 0, IPC_RMID);

    return 0;
}
