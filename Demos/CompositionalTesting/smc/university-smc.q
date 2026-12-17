/*
Simulate up to 100 runs of 200 time units and stop at the first one in which the
monitor SpecComp reaches an error location (Sect. 5.4).
*/
simulate [<=200; 100] { Machine.I, Researcher.Tea, Administration.AD, SpecComp.ERR1 } : 1 : (SpecComp.ERR1 || SpecComp.ERR2)

/*
Probability that the University violates Spec within 200 time units.
*/
Pr[<=200] (<> SpecComp.ERR1 || SpecComp.ERR2)

/*
Probability that the University violates SpecFixed within 200 time units.
A fixed, large number of runs: if none of them violates SpecFixed, the upper end
of the 95% confidence interval is about 3.7/100000, so a violation that occurs
with a higher probability is unlikely to be missed.
*/
Pr[<=200; 100000] (<> SpecFixedComp.ERR1 || SpecFixedComp.ERR2)
