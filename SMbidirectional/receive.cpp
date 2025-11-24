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
    key_t shm1 = ftok("shm1", 65);
    key_t shm2 = ftok("shm2", 75);

    key_t sem1 = ftok("sem1", 85);
    key_t sem2 = ftok("sem2", 95);

    int shmid1 = shmget(shm1, 1024, 0666);
    int shmid2 = shmget(shm2, 1024, 0666);

    int semid1 = semget(sem1, 1, 0666);
    int semid2 = semget(sem2, 1, 0666);

    char *p_to_c = (char *)shmat(shmid1, NULL, 0);
    char *c_to_p = (char *)shmat(shmid2, NULL, 0);

    // Wait for parent
    sem_wait(semid1);
    cout << "Child received: " << p_to_c << endl;

    // Send reply
    strcpy(c_to_p, "Hello Parent, Child received your message!");
    sem_signal(semid2);

    shmdt(p_to_c);
    shmdt(c_to_p);

    return 0;
}
