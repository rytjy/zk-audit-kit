pragma circom 2.1.5;

// Template only, no main: no scanner rule should fire on this file.
template Safe() {
    signal input a;
    signal output b;
    b <== a * a;
}

