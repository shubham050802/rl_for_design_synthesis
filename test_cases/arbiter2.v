module arbiter2(req0,req1,grant0,grant1);
  input req0,req1;
  output grant0,grant1;
  wire n_req0, n_req1;

  not(n_req0, req0);
  not(n_req1, req1);

  and(grant0, req0, n_req1);
  and(grant1, req1, n_req0);
endmodule
