#include <iostream>
#define N 30
using namespace std;

struct Seat {
    bool visible = true;   // true = орын бос, false = сатылған
    int num_seat;          // орын нөмірі
};

// Орындарды экранға шығару (5 қатар x 6 орын)
void showSeats(Seat A[]) {
    cout << "\n===== ЗАЛ (XX = бос емес) =====\n";
    for (int i = 0; i < N; i++) {
        if (A[i].visible)
            cout << (A[i].num_seat < 10 ? " " : "") << A[i].num_seat << " ";
        else
            cout << "XX ";
        if ((i + 1) % 6 == 0) cout << "\n";
    }
}

// Билет алу
void buyTicket(Seat A[]) {
    int k;
    cout << "Орын нөмірін енгізіңіз (1-" << N << "): ";
    cin >> k;
    if (k < 1 || k > N) {
        cout << "Қате! Мұндай орын жоқ.\n";
    } else if (!A[k - 1].visible) {
        cout << "Кешіріңіз, " << k << "-орын бос емес.\n";
    } else {
        A[k - 1].visible = false;
        cout << "Сіз " << k << "-орынға билет алдыңыз!\n";
    }
}

// Билетті қайтару
void returnTicket(Seat A[]) {
    int k;
    cout << "Қайтаратын орын нөмірі (1-" << N << "): ";
    cin >> k;
    if (k < 1 || k > N || A[k - 1].visible) {
        cout << "Бұл орынға билет сатылмаған.\n";
    } else {
        A[k - 1].visible = true;
        cout << k << "-орын қайта бос.\n";
    }
}

int main() {
    Seat A[N];
    for (int i = 0; i < N; i++) {
        A[i].visible = true;
        A[i].num_seat = i + 1;
    }

    int choice;
    do {
        cout << "\n1 - Орындарды көру\n2 - Билет алу\n3 - Билетті қайтару\n0 - Шығу\nТаңдау: ";
        cin >> choice;
        switch (choice) {
            case 1: showSeats(A); break;
            case 2: buyTicket(A); break;
            case 3: returnTicket(A); break;
            case 0: cout << "Сау болыңыз!\n"; break;
            default: cout << "Қате таңдау!\n";
        }
    } while (choice != 0);

    return 0;
}
