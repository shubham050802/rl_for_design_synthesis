module andor4(a,b,c,d,y);
  input a,b,c,d;
  output y;
  wire t1, t2;
  and(t1,a,b);
  and(t2,c,d);
  or(y,t1,t2);
endmodule
