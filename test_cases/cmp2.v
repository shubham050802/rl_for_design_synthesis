module cmp2(a0,a1,b0,b1,gt);
  input a0,a1,b0,b1;
  output gt;
  wire nb1, na1, t0, t1;

  not(nb1, b1);
  not(na1, a1);

  and(t0, a1, nb1);
  and(t1, na1, nb1, a0, b0);
  or(gt, t0, t1);
endmodule
