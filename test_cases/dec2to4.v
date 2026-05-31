module dec2to4(a0,a1,y0,y1,y2,y3);
  input a0,a1;
  output y0,y1,y2,y3;
  wire na0, na1;

  not(na0, a0);
  not(na1, a1);

  and(y0, na1, na0);
  and(y1, na1, a0);
  and(y2, a1, na0);
  and(y3, a1, a0);
endmodule
