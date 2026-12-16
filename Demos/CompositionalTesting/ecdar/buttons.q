//This file was generated for ECDAR 0.10 (UPPAAL-TIGA 4.1.12-0.16)

/*
ButtonSpec (Fig. 12a) is a well-formed specification.
*/
specification: ButtonSpec

/*
The assumption ButtonA (Fig. 12b, instance A1) and the guarantee ButtonG (Fig. 12c) are consistent.
*/
consistency: A1

/*
*/
consistency: ButtonG

/*
ButtonA || ButtonG is composable (disjoint outputs) and consistent.
*/
consistency: (A1 || ButtonG)

/*
Example 7: the weakened guarantee ButtonG >> ButtonA = (ButtonA || ButtonG) \ ButtonA
refines the specification ...
*/
refinement: ((A1 || ButtonG) \ A2) <= ButtonSpec

/*
... and vice versa, so ButtonG >> ButtonA may replace ButtonSpec in any context.
*/
refinement: ButtonSpec <= ((A1 || ButtonG) \ A2)

/*
Without the assumption the guarantee alone is too strong: ButtonSpec may produce bad!
after button2?, which ButtonG forbids.  Expected: NOT satisfied.
*/
refinement: ButtonSpec <= ButtonG

/*
ButtonG on its own does refine ButtonSpec (it only ever produces good!).
*/
refinement: ButtonG <= ButtonSpec
