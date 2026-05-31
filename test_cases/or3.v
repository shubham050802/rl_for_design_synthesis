module or3(a,b,c,y);
  input a,b,c;
  output y;
  wire t;
  or(t,a,b);
  or(y,t,c);
endmodule
