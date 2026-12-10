#include <iostream>
#define N 30
using namespace std;

struct Seat {
    bool visible = true;   // true = бос, false = брондалған
    int num_seat;
};

int main() {
    Seat A[N];
    for (int i = 0; i < N; i++) {
        A[i].visible = true;
        A[i].num_seat = i + 1;
    }

    int k;
    while (true) {
        cout << "Орын нөмірі (1-" << N << ", шығу = 0): ";
        cin >> k;
        if (k == 0) break;

        if (k < 1 || k > N)
            cout << "Мұндай орын жоқ\n";
        else if (A[k - 1].visible == false)
            cout << "Бұл орын брондалған\n";
        else {
            A[k - 1].visible = false;
            cout << A[k - 1].num_seat << "-орын брондалды!\n";
        }
    }

    return 0;
}
