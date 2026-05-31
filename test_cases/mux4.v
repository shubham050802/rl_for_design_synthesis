module mux4(a0,a1,a2,a3,s0,s1,y);
  input a0,a1,a2,a3,s0,s1;
  output y;
  wire ns0, ns1, t0,t1,t2,t3;

  not(ns0, s0);
  not(ns1, s1);

  and(t0, a0, ns1, ns0);
  and(t1, a1, ns1, s0);
  and(t2, a2, s1, ns0);
  and(t3, a3, s1, s0);
  or(y, t0, t1, t2, t3);
endmodule
