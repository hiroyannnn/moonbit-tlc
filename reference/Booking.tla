----------------------------- MODULE Booking -----------------------------
VARIABLES a, b

Init == /\ a = FALSE
        /\ b = FALSE

BookA == /\ ~a /\ ~b
         /\ a' = TRUE
         /\ UNCHANGED b

BookB == /\ ~a /\ ~b
         /\ b' = TRUE
         /\ UNCHANGED a

CancelA == /\ a
           /\ a' = FALSE
           /\ UNCHANGED b

CancelB == /\ b
           /\ b' = FALSE
           /\ UNCHANGED a

Next == BookA \/ BookB \/ CancelA \/ CancelB

NoDoubleBooking == ~(a /\ b)
=========================================================================
