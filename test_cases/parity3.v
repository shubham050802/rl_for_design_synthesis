module parity3(a0,a1,a2,p);
  input a0,a1,a2;
  output p;
  wire t;
  xor(t,a0,a1);
  xor(p,t,a2);
endmodule
