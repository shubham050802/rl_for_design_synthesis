module adder2(a0,a1,b0,b1,s0,s1,cout);
  input a0,a1,b0,b1;
  output s0,s1,cout;
  wire t0,t1,t2,t3,t4,c0;

  xor(t0, a0, b0);
  and(c0, a0, b0);
  assign s0 = t0;

  xor(t2, a1, b1);
  xor(s1, t2, c0);
  and(t3, a1, b1);
  and(t4, t2, c0);
  or(cout, t3, t4);
endmodule
