#include <iostream>
#include <sys/ipc.h>
#include <sys/shm.h>
#include <sys/sem.h>
#include <cstring>
using namespace std;

void sem_wait(int semid) {
    struct sembuf sb = {0, -1, 0};
    semop(semid, &sb, 1);
}

void sem_signal(int semid) {
    struct sembuf sb = {0, +1, 0};
    semop(semid, &sb, 1);
}

int main() {
    key_t shm1 = ftok("shm1", 65); // parent -> child
    key_t shm2 = ftok("shm2", 75); // child -> parent

    key_t sem1 = ftok("sem1", 85);
    key_t sem2 = ftok("sem2", 95);

    int shmid1 = shmget(shm1, 1024, 0666 | IPC_CREAT);
    int shmid2 = shmget(shm2, 1024, 0666 | IPC_CREAT);

    int semid1 = semget(sem1, 1, 0666 | IPC_CREAT);
    int semid2 = semget(sem2, 1, 0666 | IPC_CREAT);

    semctl(semid1, 0, SETVAL, 0);
    semctl(semid2, 0, SETVAL, 0);

    char *p_to_c = (char *)shmat(shmid1, NULL, 0);
    char *c_to_p = (char *)shmat(shmid2, NULL, 0);

    // Send message to child
    strcpy(p_to_c, "Hello Child, this is Parent!");
    cout << "Parent → Child: " << p_to_c << endl;
    sem_signal(semid1);

    // Wait for reply
    sem_wait(semid2);
    cout << "Child → Parent: " << c_to_p << endl;

    shmdt(p_to_c);
    shmdt(c_to_p);

    shmctl(shmid1, IPC_RMID, NULL);
    shmctl(shmid2, IPC_RMID, NULL);

    semctl(semid1, 0, IPC_RMID);
    semctl(semid2, 0, IPC_RMID);

    return 0;
}
