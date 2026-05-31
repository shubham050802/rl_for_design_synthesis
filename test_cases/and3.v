module and3(a,b,c,y);
  input a,b,c;
  output y;
  wire t;
  and(t,a,b);
  and(y,t,c);
endmodule
