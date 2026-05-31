module enc4to2(d0,d1,d2,d3,y0,y1);
  input d0,d1,d2,d3;
  output y0,y1;
  or(y1,d2,d3);
  or(y0,d1,d3);
endmodule
