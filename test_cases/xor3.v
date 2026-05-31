module xor3(a,b,c,y);
  input a,b,c;
  output y;
  wire t;
  xor(t,a,b);
  xor(y,t,c);
endmodule
