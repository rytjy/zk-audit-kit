pragma circom 2.1.5;

// Lexical fixture for zk_gate_scan.py self-test. Not a valid circuit.
template Risky(N) {
    signal input in;
    signal input point[2];
    signal input scope;
    signal input sel[N];
    signal output out;

    component isZero = IsZero()(point[0]);
    var bits[254] = Num2Bits_strict()(in);
    assert(N > 0);
    out <-- bits[0];
    component lt = LessThan(251);
    lt.in <== [in, 5];
    signal dummySquare <== scope * scope;
    signal x;
    x <== SomeTemplate(N)(in);
}

component main {public [scope]} = Risky(5);

