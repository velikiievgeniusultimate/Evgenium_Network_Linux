package main

import (
	"testing"
	"time"
)

func TestQuickConfirmationAndSlowLinkRecovery(t *testing.T) {
	for _, tt := range []struct {
		rtt, changes, want int
	}{{0, 0, 7000}, {125, 0, 2500}, {125, 2, 2500}, {125, 3, 7000}, {950, 0, 3800}, {2200, 1, 7000}} {
		if got := verificationBudget(time.Duration(tt.rtt)*time.Millisecond, tt.changes, 3); got.Milliseconds() != int64(tt.want) {
			t.Errorf("%+v: got %v", tt, got)
		}
	}
	if nextHealthCheck(0) != 5*time.Second || nextHealthCheck(1) > 300*time.Millisecond {
		t.Fatal("only a suspected failure should accelerate probes")
	}
}
