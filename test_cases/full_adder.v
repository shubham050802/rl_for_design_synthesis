module full_adder(a, b, cin, sum, cout);
  input a, b, cin;
  output sum, cout;
  wire t1, t2, t3;
  xor (t1, a, b);
  xor (sum, t1, cin);
  and (t2, a, b);
  and (t3, t1, cin);
  or  (cout, t2, t3);
endmodule
