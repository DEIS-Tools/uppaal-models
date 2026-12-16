//This file was generated for ECDAR 0.10 (UPPAAL-TIGA 4.1.12-0.16)

/*
Machine (Fig. 5b) is a well-formed specification: deterministic and input-enabled (Def. 5).
*/
specification: Machine

/*
Impl (Fig. 11a) is an implementation (Def. 6): output urgent, with independent progress.
*/
implementation: Impl

/*
Impl satisfies Machine (Example 6).
*/
refinement: Impl <= Machine

/*
Machine' (Fig. 11b) refines Machine.
*/
refinement: MachineP <= Machine

/*
Machine'' (Fig. 11c) is inconsistent: in B it can neither output nor let time pass (Sect. 4.2).
Expected: NOT satisfied.
*/
consistency: MachinePP

/*
The Researcher (Fig. 14a) is consistent.
*/
consistency: Researcher

/*
The Administration, as the conjunction of HalfAdm1 and HalfAdm2 (Fig. 14b, c), is consistent.
*/
consistency: (HalfAdm1 && HalfAdm2)

/*
Observation 1: the University does not refine Spec (Fig. 13a); the free tea of the Machine
leads to a publication and then to a patent without a grant.
Expected: NOT satisfied.
*/
refinement: ((HalfAdm1 && HalfAdm2) || Machine || Researcher) <= Spec

/*
With SpecFixed (Fig. 13b) the refinement holds (Sect. 4.4).
*/
refinement: ((HalfAdm1 && HalfAdm2) || Machine || Researcher) <= SpecFixed
