module shifter2(a0,a1,sel,y0,y1);
  input a0,a1,sel;
  output y0,y1;
  wire nsel, t0, t1, t2, t3;

  not(nsel, sel);

  and(t0, nsel, a0);
  and(t1, sel, a1);
  or(y0, t0, t1);

  and(t2, nsel, a1);
  and(t3, sel, a0);
  or(y1, t2, t3);
endmodule
