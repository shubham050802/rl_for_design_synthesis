module mult2(a0,a1,b0,b1,p0,p1,p2,p3);
  input a0,a1,b0,b1;
  output p0,p1,p2,p3;
  wire t0,t1,t2,t3,t4;
  and (t0,a0,b0);
  and (t1,a0,b1);
  and (t2,a1,b0);
  and (t3,a1,b1);
  xor (p1,t1,t2);
  and (t4,t1,t2);
  xor (p2,t3,t4);
  and (p3,t3,t4);
  assign p0 = t0;
endmodule
